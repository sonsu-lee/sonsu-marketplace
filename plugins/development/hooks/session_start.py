#!/usr/bin/env python3
"""Provide local workflow guidance to supported session-start hooks.

A missing router or malformed event leaves the session start alone and writes
one diagnostic line, so an update cannot fail every new session.
"""

import json
import sys
from pathlib import Path


def main() -> None:
    try:
        event = json.load(sys.stdin)
        if event.get("agent_id"):
            return
        if event.get("source") not in {"startup", "clear", "compact"}:
            return
        skill = Path(__file__).resolve().parent.parent / "skills/working-on-tasks/SKILL.md"
        context = (f"Working-on-tasks skill directory: {skill.parent}\n"
                   "Resolve its relative paths, such as references/routing.md, "
                   "against that directory.\n\n"
                   + skill.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"development bootstrap unavailable: {exc}", file=sys.stderr)
        return
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": context,
    }}))


if __name__ == "__main__":
    main()
