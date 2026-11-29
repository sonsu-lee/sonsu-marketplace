#!/usr/bin/env python3
"""Check that a pull request moves plugin versions only as a release requires.

Normal mode fails when an existing plugin's version differs from the base
revision: versions change only in a release pull request. `--release` mode
checks a `release/*` pull request instead: every plugin whose content changed
since the last release tag must carry a higher version, and a version may not
move without such a change. See CONTRIBUTING.md#release.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from release import VERSION_LINE, newer  # noqa: E402

OMP_CATALOG = Path(".omp-plugin/marketplace.json")


def git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)


def plugin_names(root: Path) -> list[str]:
    catalog = json.loads((root / OMP_CATALOG).read_text(encoding="utf-8"))
    return [entry["name"] for entry in catalog["plugins"]]


def version_at(root: Path, rev: str, name: str) -> str | None:
    result = git(root, "show", f"{rev}:plugins/{name}/plugin.json")
    if result.returncode != 0:
        return None
    return json.loads(result.stdout).get("version")


def content_change(root: Path, base: str, name: str, paths: list[str]) -> bool:
    """Whether the plugin changed anything a user loads, not only its version."""
    prefix = f"plugins/{name}/"
    for path in paths:
        if not path.startswith(prefix) or path == f"{prefix}README.md":
            continue
        if path in (f"{prefix}plugin.json", f"{prefix}.claude-plugin/plugin.json"):
            diff = git(root, "diff", "-U0", base, "HEAD", "--", path)
            others = [line for line in diff.stdout.splitlines()
                      if line.startswith(("+", "-"))
                      and not line.startswith(("+++", "---"))
                      and not VERSION_LINE.match(line)]
            if not others:
                continue
        return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", help="repository root; defaults to this checkout")
    parser.add_argument("--release", action="store_true",
                        help="check a release pull request against a release tag")
    parser.add_argument("base", help="base revision, or the last release tag with --release")
    args = parser.parse_args()

    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[1]
    diff = git(root, "diff", "--no-renames", "--name-only", "-z", args.base, "HEAD")
    if diff.returncode != 0:
        print(f"cannot diff against {args.base}", file=sys.stderr)
        return 2
    paths = [path for path in diff.stdout.split("\0") if path]
    if not paths and args.release:
        print(f"no changes since {args.base}")

    failed = False
    for name in plugin_names(root):
        before = version_at(root, args.base, name)
        after = version_at(root, "HEAD", name)
        if after is None:
            print(f"FAIL  {name}: missing at HEAD")
            failed = True
            continue
        if before is None:
            print(f"PASS  {name}: new plugin")
            continue
        if not args.release:
            if after == before:
                print(f"PASS  {name}: {before}")
            else:
                print(f"FAIL  {name}: version {before} -> {after}; versions change "
                      "only in a release pull request")
                failed = True
            continue
        changed = content_change(root, args.base, name, paths)
        if changed and not newer(after, before):
            print(f"FAIL  {name}: changed since {args.base} but version "
                  f"{before} -> {after} is not higher")
            failed = True
        elif not changed and after != before:
            print(f"FAIL  {name}: version {before} -> {after} changed without a "
                  "content change")
            failed = True
        else:
            print(f"PASS  {name}: {before} -> {after}" if changed
                  else f"PASS  {name}: {before}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
