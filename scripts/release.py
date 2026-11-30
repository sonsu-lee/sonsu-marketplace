#!/usr/bin/env python3
"""Prepare a marketplace release, or tag a merged one.

Pull requests never change plugin versions except a release pull request on a
`release/*` branch. `python3 scripts/release.py` prepares that pull request:
it bumps the plugins changed since the last release on a release branch.
`.github/workflows/release.yml` tags the merged commit; `--tag <rev>` does the
same by hand when that workflow fails. See CONTRIBUTING.md#release.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

LEVELS = ("patch", "minor", "major")
VERSION_LINE = re.compile(r'^[+-]\s*"version"\s*:')
OMP_CATALOG = Path(".omp-plugin/marketplace.json")
CLAUDE_CATALOG = Path(".claude-plugin/marketplace.json")


class ReleaseError(Exception):
    """A step failed after the release started."""


def git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)


def fail(message: str, code: int = 1) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(code)


def parse_version(value: str) -> tuple[int, ...]:
    return tuple(int(part) for part in value.split("."))


def newer(after: str, before: str) -> bool:
    try:
        return parse_version(after) > parse_version(before)
    except ValueError:
        return after != before


def bump_version(version: str, level: str) -> str:
    major, minor, patch = (int(part) for part in version.split("."))
    if level == "major":
        return f"{major + 1}.0.0"
    if level == "minor":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def level_between(before: str, after: str) -> str:
    try:
        old, new = parse_version(before), parse_version(after)
    except ValueError:
        return "change"
    if new[0] != old[0]:
        return "major"
    if new[1] != old[1]:
        return "minor"
    return "patch"


def rev_parse(root: Path, rev: str) -> str | None:
    result = git(root, "rev-parse", "--verify", f"{rev}^{{commit}}")
    return result.stdout.strip() if result.returncode == 0 else None


def subject(root: Path, rev: str) -> str:
    return git(root, "log", "-1", "--format=%s", rev).stdout.strip()


def tag_exists(root: Path, tag: str) -> bool:
    return git(root, "rev-parse", "-q", "--verify", f"refs/tags/{tag}").returncode == 0


def base_tag(root: Path, rev: str = "HEAD") -> str | None:
    result = git(root, "describe", "--tags", "--abbrev=0", "--match", "release-*", rev)
    return result.stdout.strip() if result.returncode == 0 else None


def next_tag(root: Path, day: str) -> str:
    tag = f"release-{day}"
    count = 2
    while tag_exists(root, tag):
        tag = f"release-{day}-{count}"
        count += 1
    return tag


def branch_exists(root: Path, name: str) -> bool:
    return git(root, "rev-parse", "-q", "--verify", f"refs/heads/{name}").returncode == 0


def release_branch(root: Path, day: str, tag: str) -> str:
    """Return the first free `release/v<day>[-N]`, numbered from the tag's number.

    A failed release keeps its branch behind, so a retry takes the next free number.
    """
    number = int(tag.removeprefix(f"release-{day}").lstrip("-") or 1)
    while True:
        name = f"release/v{day}" if number == 1 else f"release/v{day}-{number}"
        if not branch_exists(root, name):
            return name
        number += 1


def has_origin(root: Path) -> bool:
    return "origin" in git(root, "remote").stdout.split()


def require_origin_main(root: Path) -> str:
    """Fetch origin and return its main commit, or HEAD without an origin."""
    if not has_origin(root):
        return rev_parse(root, "HEAD") or ""
    result = git(root, "fetch", "origin", "main", "--tags")
    if result.returncode != 0:
        fail(f"cannot fetch origin/main: {result.stderr.strip()}")
    return rev_parse(root, "origin/main") or ""


def changed_paths(root: Path, base: str) -> list[str]:
    # Without renames, a file moved out of a plugin still lists its old path.
    result = git(root, "diff", "--no-renames", "--name-only", "-z", base, "HEAD")
    if result.returncode != 0:
        fail(f"cannot diff against {base}: {result.stderr.strip()}")
    return [path for path in result.stdout.split("\0") if path]


def plugin_names(root: Path, rev: str = "HEAD") -> list[str]:
    text = git(root, "show", f"{rev}:{OMP_CATALOG}").stdout
    if not text:
        fail(f"cannot read {OMP_CATALOG} at {rev}")
    return [entry["name"] for entry in json.loads(text)["plugins"]]


def version_at(root: Path, rev: str, name: str) -> str | None:
    result = git(root, "show", f"{rev}:plugins/{name}/plugin.json")
    if result.returncode != 0:
        return None
    return json.loads(result.stdout).get("version")


def current_version(root: Path, name: str) -> str:
    manifest = json.loads((root / "plugins" / name / "plugin.json")
                          .read_text(encoding="utf-8"))
    return manifest["version"]


def content_change(root: Path, base: str, rev: str, name: str) -> bool:
    """Whether a plugin changed anything a user loads, not only its version."""
    prefix = f"plugins/{name}/"
    paths = [path for path in git(root, "diff", "--no-renames", "--name-only", "-z",
                                  base, rev).stdout.split("\0") if path]
    for path in paths:
        if not path.startswith(prefix) or path == f"{prefix}README.md":
            continue
        if path in (f"{prefix}plugin.json", f"{prefix}.claude-plugin/plugin.json"):
            diff = git(root, "diff", "-U0", base, rev, "--", path)
            others = [line for line in diff.stdout.splitlines()
                      if line.startswith(("+", "-"))
                      and not line.startswith(("+++", "---"))
                      and not VERSION_LINE.match(line)]
            if not others:
                continue
        return True
    return False


def verify_release(root: Path, base: str, rev: str) -> tuple[list[str], list[str]]:
    """Fail unless every content change carries a higher version and back."""
    problems: list[str] = []
    bumped: list[str] = []
    new: list[str] = []
    for name in plugin_names(root, rev):
        before = version_at(root, base, name)
        after = version_at(root, rev, name)
        if after is None:
            problems.append(f"{name}: missing from {rev}")
            continue
        if before is None:
            new.append(f"- {name}: {after} (new)")
            continue
        changed = content_change(root, base, rev, name)
        if changed and not newer(after, before):
            problems.append(f"{name}: changed since {base} but version {before} -> {after} "
                            "is not higher")
        elif not changed and after != before:
            problems.append(f"{name}: version {before} -> {after} changed without a "
                            "content change")
        elif before != after:
            bumped.append(f"- {name}: {before} -> {after} "
                          f"({level_between(before, after)})")
    if problems:
        fail("; ".join(problems))
    return bumped, new


def targets(root: Path, name: str) -> list[tuple[Path, str]]:
    """Return each file holding this plugin's version and how to edit it."""
    places: list[tuple[Path, str]] = [(root / "plugins" / name / "plugin.json", "manifest")]
    claude_manifest = root / "plugins" / name / ".claude-plugin" / "plugin.json"
    if claude_manifest.is_file():
        places.append((claude_manifest, "manifest"))
    else:
        places.append((root / CLAUDE_CATALOG, "entry"))
    places.append((root / OMP_CATALOG, "entry"))
    return places


def write_atomically(path: Path, text: str) -> None:
    mode = path.stat().st_mode
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def set_version(path: Path, kind: str, name: str, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    if kind == "manifest":
        found = re.findall(r'"version":\s*"[^"]*"', text)
        expected = f'"version": "{old}"'
        if found != [expected]:
            raise ReleaseError(
                f"{path}: expected exactly {expected}, found {found or 'none'}; "
                "run scripts/check_plugins.py")
        text = re.sub(r'("version":\s*")[^"]+(")', rf'\g<1>{new}\g<2>', text, count=1)
    else:
        lines = text.splitlines(keepends=True)
        matches = [index for index, line in enumerate(lines)
                   if f'"name": "{name}"' in line and '"version":' in line]
        if len(matches) != 1 or f'"version": "{old}"' not in lines[matches[0]]:
            raise ReleaseError(
                f"{path}: expected one {name} entry declaring version {old}; "
                "run scripts/check_plugins.py")
        lines[matches[0]] = lines[matches[0]].replace(
            f'"version": "{old}"', f'"version": "{new}"', 1)
        text = "".join(lines)
    write_atomically(path, text)


def parse_levels(values: list[str]) -> dict[str, str]:
    levels: dict[str, str] = {}
    for value in values:
        name, separator, level = value.partition("=")
        if not separator or not name or level not in LEVELS:
            fail(f"--bump expects NAME=patch|minor|major, got {value!r}", 2)
        if name in levels:
            fail(f"--bump {name} given twice", 2)
        levels[name] = level
    return levels


def ask_level(name: str, version: str) -> str:
    answer = input(f"{name} ({version}) patch/minor/major [minor]: ").strip() or "minor"
    if answer not in LEVELS:
        fail(f"{name}: unknown level {answer!r}", 2)
    return answer


def push_tag(root: Path, tag: str) -> int:
    result = git(root, "push", "origin", tag)
    if result.returncode == 0:
        print(f"pushed {tag}")
        return 0
    print(result.stderr.strip(), file=sys.stderr)
    print(f"tag {tag} was created; retry with: git push origin {tag}", file=sys.stderr)
    return 1


def prepare(args, root: Path) -> int:
    if git(root, "symbolic-ref", "--short", "HEAD").stdout.strip() != "main":
        fail("releases are prepared on main")
    if git(root, "status", "--porcelain").stdout.strip():
        fail("the work tree is not clean; commit or stash first")
    origin = require_origin_main(root)
    start = rev_parse(root, "HEAD") or ""
    if origin and origin != start:
        fail("main differs from origin/main; pull or push before releasing")

    base = base_tag(root)
    if not base:
        fail("no release tag yet; run once with --init")

    pending: list[tuple[str, str, str]] = []
    changed: list[str] = []
    new: list[str] = []
    paths = changed_paths(root, base)
    for name in plugin_names(root):
        before = version_at(root, base, name)
        after = version_at(root, start, name)
        if before is None:
            new.append(name)
            continue
        prefix = f"plugins/{name}/"
        content = any(path.startswith(prefix) and path != f"{prefix}README.md"
                      for path in paths)
        if after != before:
            if not newer(after, before):
                fail(f"{name}: version {before} -> {after} since {base} is not higher")
            if not content_change(root, base, start, name):
                fail(f"{name}: version {before} -> {after} since {base} has no "
                     "content change; revert it")
            pending.append((name, before, after))
        elif content:
            changed.append(name)

    if not changed:
        if pending:
            print(f"versions already moved since {base}; tag the release commit "
                  "with --tag or --auto")
        elif new:
            print("new plugins ship at their initial version; the next release "
                  "records them; nothing to bump")
        else:
            print("nothing to release")
        return 0

    levels = parse_levels(args.bump)
    pending_names = {name for name, _, _ in pending}
    for name in levels:
        if name in pending_names:
            fail(f"{name} is already bumped since {base}; it belongs to the "
                 "pending release", 2)
        if name in new:
            fail(f"{name} is new since {base}; new plugins keep their initial version", 2)
        if name not in changed:
            fail(f"{name} did not change since {base} (a README-only change is not "
                 "a release)", 2)
    missing = [name for name in changed if name not in levels]
    if missing and not sys.stdin.isatty():
        fail("pass --bump for: " + ", ".join(missing), 2)

    plans: list[tuple[str, str, str, str]] = []
    for name in changed:
        version = current_version(root, name)
        level = levels.get(name) or ask_level(name, version)
        plans.append((name, version, bump_version(version, level), level))

    day = datetime.date.today().strftime("%Y.%m.%d")
    tag = next_tag(root, day)
    branch = release_branch(root, day, tag)
    notes = [f"- {name}: {old} -> {new_version} ({level})"
             for name, old, new_version, level in plans]
    notes += [f"- {name}: {before} -> {after} (pending)"
              for name, before, after in pending]
    notes += [f"- {name}: {current_version(root, name)} (new)" for name in new]

    if args.dry_run:
        print(f"{branch} from {start}, tag {tag}")
        for line in notes:
            print("  " + line)
        return 0

    created = False
    try:
        result = git(root, "switch", "-c", branch)
        if result.returncode != 0:
            raise ReleaseError(result.stderr.strip())
        created = True
        for name, old, new_version, _ in plans:
            for path, kind in targets(root, name):
                set_version(path, kind, name, old, new_version)
        paths = [str(path) for name, _, _, _ in plans for path, _ in targets(root, name)]
        result = git(root, "add", "--", *paths)
        if result.returncode != 0:
            raise ReleaseError(result.stderr.strip())
        result = git(root, "commit", "-m", f"chore(release): {day}", "-m", "\n".join(notes))
        if result.returncode != 0:
            raise ReleaseError(result.stderr.strip() or result.stdout.strip())
        result = git(root, "switch", "main")
        if result.returncode != 0:
            raise ReleaseError(result.stderr.strip())
    except BaseException as error:
        git(root, "switch", "main")
        if created:
            git(root, "branch", "-D", branch)
        reset = git(root, "reset", "--hard", start)
        if reset.returncode != 0:
            print(f"rollback failed; run: git switch main && git branch -D {branch} "
                  f"&& git reset --hard {start}", file=sys.stderr)
        else:
            print(f"reverted main to {start}", file=sys.stderr)
        print(f"release preparation failed: {error}", file=sys.stderr)
        return 1

    print(f"prepared {branch} at {rev_parse(root, branch)}")
    for line in notes:
        print("  " + line)
    print(f"merge it with a pull request titled: chore(release): {day}")
    if args.push:
        result = git(root, "push", "origin", branch)
        if result.returncode != 0:
            print(result.stderr.strip(), file=sys.stderr)
            print(f"branch {branch} was prepared; retry with: "
                  f"git push origin {branch}", file=sys.stderr)
            return 1
        print("next: gh pr create --base main --head "
              f"{branch} --title 'chore(release): {day}' --body 'Release {tag}.' --draft")
    return 0


def tag(args, root: Path, auto: bool = False) -> int:
    if has_origin(root):
        result = git(root, "fetch", "origin", "main", "--tags")
        if result.returncode != 0:
            fail(f"cannot fetch origin/main: {result.stderr.strip()}")
    rev = rev_parse(root, args.tag or args.auto)
    if rev is None:
        fail(f"unknown revision: {args.tag or args.auto}")
    message = subject(root, rev)
    match = re.match(r"chore\(release\): (\d{4}\.\d{2}\.\d{2})(?:-\d+)?(?: \(#\d+\))?$", message)
    if not auto and not match:
        fail(f"{rev[:7]} is not a release commit (subject: {message!r})")
    day = match.group(1) if match else datetime.date.today().strftime("%Y.%m.%d")

    if has_origin(root):
        if git(root, "merge-base", "--is-ancestor", rev, "origin/main").returncode != 0:
            fail(f"{rev[:7]} is not on origin/main")

    tagged = git(root, "tag", "--points-at", rev, "-l", "release-*").stdout.split()
    if tagged:
        print(f"{tagged[0]} already points at {rev[:7]}")
        return push_tag(root, tagged[0]) if args.push else 0

    base = base_tag(root, rev)
    if not base:
        if auto:
            print("no release tag yet; run scripts/release.py --init on main first")
            return 0
        fail("no release tag before this commit; run once with --init")

    if auto:
        moved = any(version_at(root, base, name) != version_at(root, rev, name)
                    for name in plugin_names(root, rev)
                    if version_at(root, base, name) is not None)
        if not moved:
            print("nothing to release")
            return 0

    bumped, new = verify_release(root, base, rev)
    if not bumped and not new:
        print("nothing to release")
        return 0

    name = next_tag(root, day)
    notes = bumped + new
    result = git(root, "tag", "-a", name, "-m", f"Release {name}\n\n" + "\n".join(notes),
                 rev)
    if result.returncode != 0:
        fail(f"cannot create {name}: {result.stderr.strip()}")
    print(f"tagged {name} at {rev[:7]}")
    for line in notes:
        print("  " + line)
    return push_tag(root, name) if args.push else 0


def init(args, root: Path) -> int:
    origin = require_origin_main(root)
    existing = base_tag(root)
    if existing:
        fail(f"a release tag already exists: {existing}")
    head = rev_parse(root, "HEAD") or ""
    if origin and origin != head:
        fail("main differs from origin/main; pull or push before the first release")
    day = datetime.date.today().strftime("%Y.%m.%d")
    name = next_tag(root, day)
    if args.dry_run:
        print(f"would tag {name} at {head[:7]}")
        return 0
    result = git(root, "tag", "-a", name, "-m", f"Release {name}\n\nFirst release.")
    if result.returncode != 0:
        fail(f"cannot create {name}: {result.stderr.strip()}")
    print(f"tagged {name} at {head[:7]}")
    return push_tag(root, name) if args.push else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", help="repository root; defaults to this checkout")
    parser.add_argument("--init", action="store_true",
                        help="tag the current main as the first release")
    parser.add_argument("--tag", metavar="REV",
                        help="verify and tag a merged release commit")
    parser.add_argument("--auto", metavar="REV",
                        help="tag a pushed commit when it moved versions")
    parser.add_argument("--bump", action="append", default=[], metavar="NAME=LEVEL")
    parser.add_argument("--dry-run", action="store_true", help="print the plan only")
    parser.add_argument("--push", action="store_true",
                        help="push the release branch or tag")
    args = parser.parse_args()

    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[1]
    if git(root, "rev-parse", "--is-inside-work-tree").returncode != 0:
        fail(f"{root} is not a git work tree")
    if args.init and (args.tag or args.auto):
        fail("--init cannot be combined with --tag or --auto", 2)
    if args.tag and args.auto:
        fail("--tag and --auto are exclusive", 2)
    if (args.tag or args.auto) and args.dry_run:
        fail("--dry-run is not supported with --tag or --auto", 2)
    if args.tag or args.auto:
        return tag(args, root, auto=bool(args.auto))
    if args.init:
        return init(args, root)
    return prepare(args, root)


if __name__ == "__main__":
    sys.exit(main())
