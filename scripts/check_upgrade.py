#!/usr/bin/env python3
"""Check that installed plugins survive a marketplace update.

Install the packages present in a previous revision into fresh client homes,
replace the marketplace files with the current tree, run each client's update
path, and verify the installed state. The check uses a local-path marketplace
because it must run without network or credentials; a client's Git snapshot
refresh remains the client's responsibility.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
from io import BytesIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_plugins import (  # noqa: E402
    REQUEST_TIMEOUT, Receiver, Result, Skill, codex_app_server, codex_hooks_result,
    declares_codex_hooks, expect_once, install_claude, install_codex, install_omp,
    load_marketplace, run, tail,
)

CLIENTS = ("omp", "codex", "claude")
COPY = ("plugins", ".omp-plugin", ".agents", ".claude-plugin")
IGNORE = shutil.ignore_patterns("node_modules", "__pycache__", ".git", "*.pyc")


def git(root: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["git", *args], cwd=root, capture_output=True)


def release_tag(root: Path) -> str | None:
    result = git(root, "describe", "--tags", "--abbrev=0", "--match", "release-*")
    return result.stdout.decode().strip() if result.returncode == 0 else None


def extract(root: Path, rev: str, target: Path) -> None:
    result = git(root, "archive", "--format=tar", rev)
    if result.returncode != 0:
        raise RuntimeError(f"git archive {rev}: {result.stderr.decode().strip()}")
    target.mkdir(parents=True)
    with tarfile.open(fileobj=BytesIO(result.stdout)) as archive:
        archive.extractall(target)


def replace(market: Path, root: Path) -> None:
    for name in COPY:
        target = market / name
        if target.is_dir():
            shutil.rmtree(target)
        elif target.exists():
            target.unlink()
        shutil.copytree(root / name, target, ignore=IGNORE)


def versions(root: Path, names: list[str]) -> dict[str, str]:
    found = {}
    for name in names:
        manifest = root / "plugins" / name / "plugin.json"
        if manifest.is_file():
            found[name] = json.loads(manifest.read_text(encoding="utf-8"))["version"]
    return found


def wanted_skills(skills: list[Skill], plugins: list[str], qualified: bool) -> list[str]:
    return [f"{skill.plugin}:{skill.name}" if qualified else skill.name
            for skill in skills if skill.plugin in plugins]


def parse_omp_versions(text: str, market: str) -> dict[str, str]:
    found = {}
    for entry in json.loads(text).get("marketplace", []):
        plugin_id = str(entry.get("id", ""))
        if not plugin_id.endswith(f"@{market}"):
            continue
        entries = entry.get("entries") or []
        if entries:
            found[plugin_id.rsplit("@", 1)[0]] = str(entries[0].get("version"))
    return found


def parse_claude_versions(text: str, market: str) -> dict[str, str]:
    return {str(entry["id"]).rsplit("@", 1)[0]: str(entry.get("version"))
            for entry in json.loads(text)
            if str(entry.get("id", "")).endswith(f"@{market}") and entry.get("enabled")}


def check_versions(client: str, found: dict[str, str], plugins: list[str],
                   wanted: dict[str, str]) -> Result:
    problems = [f"{p}: {found.get(p, 'missing')} != {wanted.get(p)}"
                for p in plugins if found.get(p) != wanted.get(p)]
    return Result(client, "version", not problems, "; ".join(problems))


def relevant_warnings(warnings: list[object], market: str, plugins: list[str]) -> list[str]:
    texts = [f"{w.get('skillPath', '')} {w.get('message', '')}" if isinstance(w, dict) else str(w)
             for w in warnings]
    return [text for text in texts if market in text or any(p in text for p in plugins)]


def check_omp_upgrade(market_dir: Path, root: Path, market: str, plugins: list[str],
                      wanted: dict[str, str], skills: list[Skill], tmp: Path) -> list[Result]:
    home, target = tmp / "omp-home", tmp / "omp-target"
    env, failures = install_omp(market_dir, market, plugins, home, target)
    if failures:
        return [Result("omp", "install", False, "; ".join(failures))]
    replace(market_dir, root)
    proc = run(["omp", "plugin", "upgrade"], env, target)
    if proc.returncode != 0:
        return [Result("omp", "upgrade", False, tail(proc))]
    listing = run(["omp", "plugin", "list", "--json"], env, target)
    if listing.returncode != 0:
        return [Result("omp", "upgrade", False, tail(listing))]
    results = [check_versions("omp", parse_omp_versions(listing.stdout, market),
                              plugins, wanted)]

    listed = run(["omp", "skill", "list", "--json"], env, target)
    if listed.returncode != 0:
        return results + [Result("omp", "discovery", False, tail(listed))]
    data = json.loads(listed.stdout)
    cache = (home / ".omp/plugins/cache/plugins").resolve()
    found = [skill["name"] for skill in data.get("skills", [])
             if str(cache) in str(Path(skill.get("filePath", "")).resolve())]
    problems = [expect_once(found, wanted_skills(skills, plugins, qualified=False))]
    problems += [f"warning: {w}" for w in relevant_warnings(data.get("warnings", []), market, plugins)]
    detail = "; ".join(p for p in problems if p)
    return results + [Result("omp", "discovery", not detail, detail)]


def check_claude_upgrade(market_dir: Path, root: Path, market: str, plugins: list[str],
                         wanted: dict[str, str], skills: list[Skill], tmp: Path) -> list[Result]:
    home, target = tmp / "claude-home", tmp / "claude-target"
    env, failures = install_claude(market_dir, market, plugins, home, target)
    if failures:
        return [Result("claude", "install", False, "; ".join(failures))]
    replace(market_dir, root)
    problems = []
    for plugin in plugins:
        proc = run(["claude", "plugin", "update", f"{plugin}@{market}", "-y", "--json"],
                   env, target)
        if proc.returncode != 0:
            problems.append(f"{plugin}: {tail(proc)}")
    results = [Result("claude", "upgrade", not problems, "; ".join(problems))]
    listing = run(["claude", "plugin", "list", "--json"], env, target)
    if listing.returncode != 0:
        return results + [Result("claude", "version", False, tail(listing))]
    results.append(check_versions("claude", parse_claude_versions(listing.stdout, market),
                                  plugins, wanted))

    receiver = Receiver()
    try:
        run_env = dict(env, ANTHROPIC_BASE_URL=f"http://127.0.0.1:{receiver.port}",
                       ANTHROPIC_API_KEY="placeholder")
        proc = run(["claude", "-p", "--output-format", "stream-json", "--verbose",
                    "List nothing."], run_env, target, timeout=REQUEST_TIMEOUT)
        init = next((json.loads(line) for line in proc.stdout.splitlines()
                     if '"subtype":"init"' in line.replace(" ", "")), None)
        detail = (f"no init event: {tail(proc)}" if init is None else
                  expect_once(init.get("skills", []),
                              wanted_skills(skills, plugins, qualified=True)))
        results.append(Result("claude", "discovery", not detail, detail))
    finally:
        receiver.close()
    return results


def check_codex_upgrade(market_dir: Path, root: Path, market: str, plugins: list[str],
                        _wanted: dict[str, str], skills: list[Skill], tmp: Path) -> list[Result]:
    home, target = tmp / "codex-home", tmp / "codex-target"
    env, failures, _ = install_codex(market_dir, market, plugins, home, target)
    if failures:
        return [Result("codex", "install", False, "; ".join(failures))]
    replace(market_dir, root)
    problems, added = [], {}
    for plugin in plugins:
        run(["codex", "plugin", "remove", f"{plugin}@{market}"], env, target)
        proc = run(["codex", "plugin", "add", f"{plugin}@{market}", "--json"], env, target)
        if proc.returncode != 0:
            problems.append(f"{plugin}: {tail(proc)}")
            continue
        try:
            record = json.loads(proc.stdout)
            added[plugin] = {"pluginId": record["pluginId"],
                             "installedPath": record["installedPath"]}
        except (ValueError, KeyError, TypeError):
            problems.append(f"{plugin}: unexpected plugin add output")
    results = [Result("codex", "upgrade", not problems, "; ".join(problems))]

    listing = run(["codex", "plugin", "list", "--marketplace", market, "--json"], env, target)
    try:
        installed = {p["name"]: p for p in json.loads(listing.stdout)["installed"]}
    except (ValueError, KeyError):
        installed = {}
        problems.append(f"plugin list: {tail(listing)}")
    missing = [p for p in plugins
               if not installed.get(p, {}).get("installed")
               or not installed.get(p, {}).get("enabled")]
    detail = "; ".join(problems + ([f"not installed and enabled: {', '.join(missing)}"]
                                   if missing else []))
    results.append(Result("codex", "install", not detail, detail))

    try:
        skill_listing, hook_listing = codex_app_server(env, target, [
            ("skills/list", {"cwds": [str(target)], "forceReload": True}),
            ("hooks/list", {"cwds": [str(target)]}),
        ])
        data = skill_listing["result"]["data"]
        errors = [str(e) for entry in data for e in entry.get("errors", [])]
        codex_home = str((home / ".codex").resolve())
        found = [skill["name"] for entry in data for skill in entry.get("skills", [])
                 if codex_home in str(Path(skill.get("path", "")).resolve())]
        problems = [expect_once(found, wanted_skills(skills, plugins, qualified=True)),
                    "; ".join(errors)]
        detail = "; ".join(p for p in problems if p)
        results.append(Result("codex", "discovery", not detail, detail))
        declared = {p for p in plugins if declares_codex_hooks(root / "plugins" / p)}
        results.append(codex_hooks_result(hook_listing, added, declared))
    except (KeyError, TypeError, ValueError, OSError) as exc:
        results.append(Result("codex", "discovery", False, f"app-server: {exc!r}"))
    return results


CHECKERS = {"omp": check_omp_upgrade, "codex": check_codex_upgrade,
            "claude": check_claude_upgrade}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--from", dest="base", help="revision to install before upgrading")
    parser.add_argument("--clients", default=",".join(CLIENTS))
    parser.add_argument("--keep-temp", action="store_true")
    args = parser.parse_args()

    root = args.root.resolve()
    base_rev = args.base or release_tag(root)
    if not base_rev:
        print("no release tag to upgrade from; skipping")
        return 0
    if git(root, "rev-parse", "--verify", f"{base_rev}^{{commit}}").returncode != 0:
        print(f"cannot resolve {base_rev}", file=sys.stderr)
        return 2
    clients = [c.strip() for c in args.clients.split(",") if c.strip()]
    unknown = [c for c in clients if c not in CLIENTS]
    if unknown or not clients:
        parser.error(f"unknown clients: {', '.join(unknown)}" if unknown
                     else "--clients needs at least one client")

    market, head_names, head_skills, results = load_marketplace(root)
    if any(not result.ok for result in results):
        for result in results:
            print(f"FAIL  {result.client:<7} {result.check:<10} {result.detail}")
        return 1

    tmp = Path(tempfile.mkdtemp(prefix="check-upgrade-"))
    try:
        base = tmp / "base"
        extract(root, base_rev, base)
        base_market, base_names, _, base_results = load_marketplace(base)
        failures = [result for result in base_results if not result.ok]
        if failures or base_market != market:
            for result in failures:
                print(f"FAIL  {result.client:<7} {result.check:<10} {result.detail}")
            if base_market != market:
                print(f"FAIL  -       upgrade    marketplace renamed: {base_market} -> {market}")
            return 1
        plugins = [name for name in head_names if name in base_names]
        if not plugins:
            print("no package exists in both revisions; skipping")
            return 0
        wanted = versions(root, plugins)
        print(f"{len(plugins)} plugins checked through an upgrade from {base_rev}")
        for client in clients:
            if not shutil.which(client):
                print(f"FAIL  {client:<7} install    {client} not found on PATH")
                return 1
            market_dir = tmp / f"{client}-market"
            shutil.copytree(base, market_dir)
            try:
                results = CHECKERS[client](market_dir, root, market, plugins, wanted,
                                           head_skills, tmp)
            except Exception as exc:  # report, do not hide, unexpected failures
                results = [Result(client, "error", False, repr(exc))]
            for result in results:
                status = "PASS" if result.ok else "FAIL"
                line = f"{status}  {result.client:<7} {result.check:<10}"
                print(line + (f" {result.detail}" if result.detail else ""))
            if any(not result.ok for result in results):
                return 1
    finally:
        if args.keep_temp:
            print(f"temporary homes kept in {tmp}")
        else:
            shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
