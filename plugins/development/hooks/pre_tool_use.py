#!/usr/bin/env python3
"""Request host confirmation for recognized sensitive tool actions.

A load or policy failure makes no decision and writes one diagnostic line; an
action that cannot be evaluated is asked about or denied. This keeps a broken
update from blocking every matched call while leaving an uncertain action to
the user.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True


def load_policy() -> tuple[list[re.Pattern[str]], re.Pattern[str]]:
    policy = json.loads((Path(__file__).parent / "policy.json").read_text(encoding="utf-8"))
    return (
        [re.compile(pattern, re.IGNORECASE) for pattern in policy["shellPatterns"]],
        re.compile(policy["remoteMutationPattern"], re.IGNORECASE),
    )


def reason_for(event: dict, shell_patterns: list[re.Pattern[str]],
               remote_mutation: re.Pattern[str]) -> str | None:
    name = str(event.get("tool_name", ""))
    data = event.get("tool_input")
    data = data if isinstance(data, dict) else {}
    if remote_mutation.search(name):
        return "Remote mutation requires explicit approval."
    if name.lower() in {"bash", "shell", "exec_command"}:
        command = data.get("command", "")
        if isinstance(command, str) and any(p.search(command) for p in shell_patterns):
            return "Commit, publication, merge, deployment, or destructive action requires explicit approval."
    if name.lower() in {"write", "edit", "notebookedit", "apply_patch"}:
        paths = [data.get("file_path") or data.get("path") or data.get("notebook_path")]
        patch = data.get("command") or data.get("input")
        if isinstance(patch, str):
            paths.extend(re.findall(r"^\*\*\* (?:(?:Add|Update|Delete) File|Move to): (.+)$", patch, re.MULTILINE))
        root = Path(event.get("cwd") or os.getcwd()).resolve()
        for path in paths:
            if not isinstance(path, str):
                continue
            if remote_mutation.search(path) or re.match(r"^(ssh|cfg|issue|pr)://", path, re.IGNORECASE):
                return "Remote mutation requires explicit approval."
            target = Path(path).expanduser()
            if "://" not in path and not (root / target).resolve().is_relative_to(root):
                return "A write outside the current workspace requires explicit approval."
    return None


def emit(decision: str, reason: str) -> None:
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": reason,
    }}))


def main() -> None:
    event = json.load(sys.stdin)
    shell_patterns, remote_mutation = load_policy()
    claude = sys.argv[1:] == ["--client", "claude"]
    try:
        reason = reason_for(event, shell_patterns, remote_mutation)
    except Exception as exc:
        # 評価できない操作を黙って許可しない。Claude は確認を求め、Codex は拒否する。
        emit("ask" if claude else "deny",
             f"development guard could not evaluate this action ({exc}); "
             + ("confirm manually before continuing." if claude
                else "only the user can perform the action separately."))
        return
    if not reason:
        return
    # Codex は PreToolUse で確認できないため、証拠の有無に関係なく拒否する。
    decision = "deny"
    if claude:
        try:
            from evidence import gate_event
            evidence = gate_event(event)
            if evidence["state"] == "blocked":
                reason = evidence["reason"]
            else:
                decision = "ask"
                if evidence["state"] == "pass":
                    reason += f" Verified tree {evidence['tree']}; checks: {json.dumps(evidence['checks'])}."
                elif evidence["state"] == "unverified":
                    reason += f" {evidence['reason']}"
        except Exception as exc:
            decision = "ask"
            reason += (f" The evidence check could not run ({exc}); "
                       "confirm manually before continuing.")
    else:
        reason += " This client cannot prompt from this hook. Do not retry through another tool or command; only the user can perform the action separately."
    emit(decision, reason)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"development guard unavailable: {exc}", file=sys.stderr)
