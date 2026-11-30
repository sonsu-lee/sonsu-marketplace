"""Exercise the release preparation, tagging, and the version check."""

from __future__ import annotations

import datetime
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
RELEASE = SCRIPTS / "release.py"
CHECK = SCRIPTS / "check_no_version_changes.py"

TODAY = datetime.date.today().strftime("%Y.%m.%d")
BASE_TAG = "release-2020.01.01"
BRANCH = f"release/v{TODAY}"

OMP_CATALOG = '{"name": "m", "owner": {"name": "o"}, "plugins": [\n%s\n]}\n'
CLAUDE_CATALOG = '{"name": "m", "owner": {"name": "o"}, "plugins": [\n%s\n]}\n'


def omp_entry(name, version="0.1.0"):
    return (f'  {{"name": "{name}", "source": "./plugins/{name}", '
            f'"version": "{version}"}}')


def claude_entry(name, version="0.1.0"):
    tail = f', "version": "{version}"' if version else ""
    return f'  {{"name": "{name}", "source": "./plugins/{name}"{tail}}}'


def manifest(name, version="0.1.0"):
    return (f'{{\n  "name": "{name}",\n  "version": "{version}"\n}}\n')


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.com")
        self.write("plugins/alpha/plugin.json", manifest("alpha"))
        self.write("plugins/alpha/skills/a/SKILL.md", "alpha\n")
        self.write("plugins/beta/plugin.json", manifest("beta"))
        self.write("plugins/beta/README.md", "beta\n")
        self.write("plugins/beta/skills/b/SKILL.md", "beta\n")
        self.write("plugins/delta/plugin.json", manifest("delta"))
        self.write("plugins/delta/.claude-plugin/plugin.json", manifest("delta"))
        self.write("plugins/delta/skills/d/SKILL.md", "delta\n")
        self.write_catalogs(["alpha", "beta", "delta"])
        self.commit("fixture")

    # -- helpers ----------------------------------------------------------

    def git(self, *args, check=True):
        return subprocess.run(["git", *args], cwd=self.root, capture_output=True,
                              text=True, check=check)

    def write(self, relative: str, text: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def read(self, relative: str) -> str:
        return (self.root / relative).read_text(encoding="utf-8")

    def show(self, rev: str, relative: str) -> str:
        return self.git("show", f"{rev}:{relative}").stdout

    def write_catalogs(self, names) -> None:
        omp = ",\n".join(omp_entry(name) for name in names)
        claude = ",\n".join(
            claude_entry(name, "" if name == "delta" else "0.1.0")
            for name in names)
        self.write(".omp-plugin/marketplace.json", OMP_CATALOG % omp)
        self.write(".claude-plugin/marketplace.json", CLAUDE_CATALOG % claude)

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-m", message)
        return self.git("rev-parse", "HEAD").stdout.strip()

    def add_plugin(self, name):
        self.write(f"plugins/{name}/plugin.json", manifest(name))
        self.write(f"plugins/{name}/skills/{name}/SKILL.md", f"{name}\n")
        names = ["alpha", "beta", "delta", name]
        self.write_catalogs(names)

    def bump(self, name, old, new):
        """Raise one plugin's version in the same three places the release writes."""
        self.write(f"plugins/{name}/plugin.json",
                   self.read(f"plugins/{name}/plugin.json").replace(
                       f'"version": "{old}"', f'"version": "{new}"', 1))
        manifest_path = f"plugins/{name}/.claude-plugin/plugin.json"
        if (self.root / manifest_path).is_file():
            self.write(manifest_path, self.read(manifest_path).replace(
                f'"version": "{old}"', f'"version": "{new}"', 1))
        else:
            self.write(".claude-plugin/marketplace.json",
                       self.edit_entry(".claude-plugin/marketplace.json", name, old, new))
        self.write(".omp-plugin/marketplace.json",
                   self.edit_entry(".omp-plugin/marketplace.json", name, old, new))

    def edit_entry(self, relative, name, old, new):
        lines = self.read(relative).splitlines(keepends=True)
        for index, line in enumerate(lines):
            if f'"name": "{name}"' in line and f'"version": "{old}"' in line:
                lines[index] = line.replace(f'"version": "{old}"',
                                            f'"version": "{new}"', 1)
                return "".join(lines)
        raise AssertionError(f"{relative} has no {name} entry at {old}")

    def tag(self, name=BASE_TAG):
        self.git("tag", "-a", name, "-m", name)

    def release_commit(self, name="alpha", old="0.1.0", new="0.2.0"):
        """Commit a release-shaped bump, as a squash merge would."""
        self.bump(name, old, new)
        return self.commit(f"chore(release): {TODAY}")

    def run_script(self, script, *args, env=None):
        merged = dict(os.environ)
        merged.pop("GIT_DIR", None)
        merged.pop("GIT_WORK_TREE", None)
        if env:
            merged.update(env)
        return subprocess.run(
            [sys.executable, str(script), "--root", str(self.root), *args],
            cwd=self.root, capture_output=True, text=True,
            stdin=subprocess.DEVNULL, env=merged)

    def run_release(self, *args, env=None):
        return self.run_script(RELEASE, *args, env=env)

    def tags(self):
        return sorted(self.git("tag", "-l").stdout.split())

    def branches(self):
        return sorted(self.git("branch", "--format=%(refname:short)").stdout.split())

    def head(self):
        return self.git("rev-parse", "HEAD").stdout.strip()

    def status(self):
        return self.git("status", "--porcelain").stdout

    def tag_message(self, tag):
        return self.git("tag", "-l", "--format=%(contents)", tag).stdout

    # -- preparation ------------------------------------------------------

    def test_no_base_tag_requires_init(self):
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.commit("change alpha")
        result = self.run_release()
        self.assertEqual(result.returncode, 1)
        self.assertIn("--init", result.stdout + result.stderr)
        self.assertEqual(self.tags(), [])
        self.assertEqual(self.branches(), ["main"])

    def test_dirty_worktree_is_refused(self):
        self.tag()
        self.write("scratch.txt", "dirty\n")
        start = self.head()
        result = self.run_release("--bump", "alpha=minor")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.head(), start)
        self.assertEqual(self.branches(), ["main"])

    def test_init_tags_head_without_commit(self):
        start = self.head()
        result = self.run_release("--init")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.tags(), [f"release-{TODAY}"])
        self.assertEqual(self.head(), start)

    def test_prepare_creates_release_branch(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.write("plugins/delta/skills/d/SKILL.md", "changed\n")
        self.write("plugins/beta/README.md", "changed\n")
        self.add_plugin("charlie")
        self.commit("changes")
        start = self.head()

        result = self.run_release("--bump", "alpha=minor", "--bump", "delta=patch")
        self.assertEqual(result.returncode, 0, result.stderr)

        self.assertIn(BRANCH, self.branches())
        self.assertEqual(self.git("rev-parse", "HEAD").stdout.strip(), start)
        self.assertEqual(self.git("log", "-1", "--format=%s", BRANCH).stdout.strip(),
                         f"chore(release): {TODAY}")
        self.assertEqual(self.tags(), [BASE_TAG])
        self.assertEqual(self.status(), "")

        self.assertIn('"version": "0.2.0"', self.show(BRANCH, "plugins/alpha/plugin.json"))
        self.assertIn('"name": "alpha", "source": "./plugins/alpha", "version": "0.2.0"',
                      self.show(BRANCH, ".omp-plugin/marketplace.json"))
        self.assertIn('"name": "alpha", "source": "./plugins/alpha", "version": "0.2.0"',
                      self.show(BRANCH, ".claude-plugin/marketplace.json"))

        self.assertIn('"version": "0.1.1"', self.show(BRANCH, "plugins/delta/plugin.json"))
        self.assertIn('"version": "0.1.1"',
                      self.show(BRANCH, "plugins/delta/.claude-plugin/plugin.json"))
        self.assertIn('"name": "delta", "source": "./plugins/delta", "version": "0.1.1"',
                      self.show(BRANCH, ".omp-plugin/marketplace.json"))
        self.assertNotIn('"name": "delta", "source": "./plugins/delta", "version"',
                         self.show(BRANCH, ".claude-plugin/marketplace.json"))

        self.assertIn('"version": "0.1.0"', self.show(BRANCH, "plugins/beta/plugin.json"))
        self.assertIn('"version": "0.1.0"', self.show(BRANCH, "plugins/charlie/plugin.json"))

    def test_dry_run_creates_nothing(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.commit("change alpha")
        start = self.head()
        result = self.run_release("--dry-run", "--bump", "alpha=minor")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(BRANCH, result.stdout)
        self.assertIn("alpha", result.stdout)
        self.assertEqual(self.head(), start)
        self.assertEqual(self.branches(), ["main"])
        self.assertEqual(self.tags(), [BASE_TAG])

    def test_missing_levels_reported_together(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.write("plugins/delta/skills/d/SKILL.md", "changed\n")
        self.commit("changes")
        result = self.run_release()
        self.assertEqual(result.returncode, 2)
        self.assertIn("alpha", result.stderr)
        self.assertIn("delta", result.stderr)
        self.assertEqual(self.branches(), ["main"])

    def test_prepare_commit_failure_cleans_up(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.commit("change alpha")
        start = self.head()
        hook = self.root / ".git/hooks/commit-msg"
        hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)

        result = self.run_release("--bump", "alpha=minor")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.head(), start)
        self.assertEqual(self.branches(), ["main"])
        self.assertEqual(self.tags(), [BASE_TAG])
        self.assertEqual(self.status(), "")

    def test_prepare_push_failure_keeps_branch(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.commit("change alpha")
        start = self.head()

        result = self.run_release("--bump", "alpha=minor", "--push")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"git push origin {BRANCH}", result.stdout + result.stderr)
        self.assertIn(BRANCH, self.branches())
        self.assertEqual(self.git("rev-parse", "HEAD").stdout.strip(), start)

    def test_prepare_with_only_new_plugin(self):
        self.tag()
        self.add_plugin("charlie")
        self.commit("add charlie")
        start = self.head()
        result = self.run_release()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("initial version", result.stdout)
        self.assertEqual(self.head(), start)
        self.assertEqual(self.branches(), ["main"])
        self.assertEqual(self.tags(), [BASE_TAG])

    def test_prepare_offers_tag_for_pending_release(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.release_commit()
        start = self.head()
        result = self.run_release()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--tag", result.stdout)
        self.assertEqual(self.head(), start)
        self.assertEqual(self.branches(), ["main"])

    def test_prepare_completes_stale_release(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.release_commit()
        self.write("plugins/beta/skills/b/SKILL.md", "changed\n")
        self.commit("change beta")
        result = self.run_release("--bump", "beta=patch")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(BRANCH, self.branches())
        self.assertIn('"version": "0.1.1"', self.show(BRANCH, "plugins/beta/plugin.json"))
        self.assertIn('"version": "0.2.0"', self.show(BRANCH, "plugins/alpha/plugin.json"))

        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--squash", BRANCH)
        self.commit(f"chore(release): {TODAY}")
        result = self.run_release("--auto", "HEAD")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"release-{TODAY}", self.tags())

    def test_prepare_retries_with_a_free_branch(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.commit("change alpha")
        self.assertEqual(self.run_release("--bump", "alpha=minor").returncode, 0)

        # The release pull request is squash merged; its branch stays behind.
        self.git("merge", "-q", "--squash", BRANCH)
        self.commit(f"chore(release): {TODAY}")
        self.assertIn(BRANCH, self.branches())

        self.write("plugins/beta/skills/b/SKILL.md", "changed\n")
        self.commit("change beta")
        start = self.head()

        result = self.run_release("--bump", "beta=patch")
        self.assertEqual(result.returncode, 0, result.stderr)
        retry = f"{BRANCH}-2"
        self.assertIn(retry, self.branches())
        self.assertIn('"version": "0.2.0"', self.show(retry, "plugins/alpha/plugin.json"))
        self.assertIn('"version": "0.1.1"', self.show(retry, "plugins/beta/plugin.json"))
        self.assertEqual(self.head(), start)

        self.git("merge", "-q", "--squash", retry)
        self.commit(f"chore(release): {TODAY}")
        result = self.run_release("--auto", "HEAD")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"release-{TODAY}", self.tags())

    def test_retry_branch_numbers_follow_the_day(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.commit("change alpha")
        self.assertEqual(self.run_release("--bump", "alpha=minor").returncode, 0)
        self.git("merge", "-q", "--squash", BRANCH)
        self.commit(f"chore(release): {TODAY}")
        self.assertEqual(self.run_release("--tag", "HEAD").returncode, 0)

        # A second release prepared but not tagged yet keeps release/vTODAY-2.
        self.write("plugins/beta/skills/b/SKILL.md", "changed\n")
        self.commit("change beta")
        self.assertEqual(self.run_release("--bump", "beta=patch").returncode, 0)
        self.assertIn(f"{BRANCH}-2", self.branches())

        self.write("plugins/delta/skills/d/SKILL.md", "changed\n")
        self.commit("change delta")
        result = self.run_release("--dry-run", "--bump", "beta=patch",
                                  "--bump", "delta=patch")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"{BRANCH}-3", result.stdout)
        self.assertNotIn(f"{BRANCH}-2-2", result.stdout)

    def test_prepare_rejects_pending_bump(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.release_commit()
        self.write("plugins/beta/skills/b/SKILL.md", "changed\n")
        self.commit("change beta")
        result = self.run_release("--bump", "alpha=minor", "--bump", "beta=patch")
        self.assertEqual(result.returncode, 2)
        self.assertIn("already bumped", result.stderr)

    # -- tagging ----------------------------------------------------------

    def test_tag_merged_release(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.commit("change alpha")
        release = self.release_commit()

        result = self.run_release("--tag", "HEAD")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"release-{TODAY}", self.tags())
        self.assertEqual(self.git("rev-parse", f"release-{TODAY}^{{commit}}").stdout.strip(),
                         release)
        message = self.tag_message(f"release-{TODAY}")
        self.assertIn("- alpha: 0.1.0 -> 0.2.0 (minor)", message)

    def test_tag_is_idempotent(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.commit("change alpha")
        self.release_commit()
        self.assertEqual(self.run_release("--tag", "HEAD").returncode, 0)
        result = self.run_release("--tag", "HEAD")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("already points at", result.stdout)

    def test_tag_older_commit_after_intervening_merge(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.commit("change alpha")
        release = self.release_commit()
        self.write("plugins/beta/README.md", "later\n")
        later = self.commit("later change")

        result = self.run_release("--tag", release)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git("rev-parse", f"release-{TODAY}^{{commit}}").stdout.strip(),
                         release)
        self.assertEqual(self.head(), later)

    def test_tag_rejects_bump_without_content(self):
        self.tag()
        self.release_commit()
        result = self.run_release("--tag", "HEAD")
        self.assertEqual(result.returncode, 1)
        self.assertIn("without a content change", result.stderr)
        self.assertEqual(self.tags(), [BASE_TAG])

    def test_tag_rejects_non_release_subject(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.commit("feat: not a release")
        result = self.run_release("--tag", "HEAD")
        self.assertEqual(result.returncode, 1)
        self.assertIn("not a release commit", result.stderr)

    def test_tag_accepts_squash_suffix(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.commit("change alpha")
        self.bump("alpha", "0.1.0", "0.2.0")
        self.commit(f"chore(release): {TODAY} (#45)")
        result = self.run_release("--tag", "HEAD")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git("rev-parse", f"release-{TODAY}^{{commit}}").stdout.strip(),
                         self.head())

    def test_auto_ignores_ordinary_merge(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.commit("change alpha")
        result = self.run_release("--auto", "HEAD")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("nothing to release", result.stdout)
        self.assertEqual(self.tags(), [BASE_TAG])

    def test_auto_tags_release_with_any_subject(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.commit("change alpha")
        self.bump("alpha", "0.1.0", "0.2.0")
        self.commit("Merge pull request #1 from release/v2026")
        result = self.run_release("--auto", "HEAD")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.tags(), sorted([BASE_TAG, f"release-{TODAY}"]))

    def test_auto_rejects_partial_release(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.write("plugins/delta/skills/d/SKILL.md", "changed\n")
        self.commit("changes")
        self.bump("alpha", "0.1.0", "0.2.0")
        self.commit(f"chore(release): {TODAY}")
        result = self.run_release("--auto", "HEAD")
        self.assertEqual(result.returncode, 1)
        self.assertIn("delta", result.stderr)
        self.assertEqual(self.tags(), [BASE_TAG])

    def test_second_release_same_day_gets_suffix(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.commit("change alpha")
        self.release_commit()
        self.assertEqual(self.run_release("--tag", "HEAD").returncode, 0)

        self.write("plugins/beta/skills/b/SKILL.md", "changed\n")
        self.commit("change beta")
        self.bump("beta", "0.1.0", "0.1.1")
        self.commit(f"chore(release): {TODAY}")
        result = self.run_release("--tag", "HEAD")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"release-{TODAY}-2", self.tags())

    # -- version check ----------------------------------------------------

    def test_normal_mode_forbids_version_change(self):
        base = self.head()
        self.write("plugins/alpha/plugin.json", manifest("alpha", "0.2.0"))
        self.commit("bump alpha")
        result = self.run_script(CHECK, base)
        self.assertEqual(result.returncode, 1)
        self.assertIn("alpha", result.stdout)

        self.write("plugins/alpha/plugin.json", manifest("alpha", "0.1.0"))
        self.commit("restore alpha")
        self.assertEqual(self.run_script(CHECK, base).returncode, 0)

    def test_release_mode_accepts_complete_release(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.commit("change alpha")
        self.release_commit()
        self.assertEqual(self.run_script(CHECK, "--release", BASE_TAG).returncode, 0)

    def test_release_mode_rejects_missing_bump(self):
        self.tag()
        self.write("plugins/alpha/skills/a/SKILL.md", "changed\n")
        self.commit("change alpha")
        result = self.run_script(CHECK, "--release", BASE_TAG)
        self.assertEqual(result.returncode, 1)
        self.assertIn("not higher", result.stdout)

    def test_release_mode_rejects_version_only(self):
        self.tag()
        self.release_commit()
        result = self.run_script(CHECK, "--release", BASE_TAG)
        self.assertEqual(result.returncode, 1)
        self.assertIn("without a content change", result.stdout)

    def test_release_mode_accepts_new_plugin(self):
        self.tag()
        self.add_plugin("charlie")
        self.commit("add charlie")
        self.assertEqual(self.run_script(CHECK, "--release", BASE_TAG).returncode, 0)

    def test_normal_mode_accepts_added_skill(self):
        base = self.head()
        self.write("plugins/alpha/skills/extra/SKILL.md", "extra\n")
        self.commit("add alpha skill")
        self.assertEqual(self.run_script(CHECK, base).returncode, 0)

    def test_normal_mode_rejects_removed_skill(self):
        base = self.head()
        (self.root / "plugins/alpha/skills/a/SKILL.md").unlink()
        self.commit("remove alpha skill")
        result = self.run_script(CHECK, base)
        self.assertEqual(result.returncode, 1)
        self.assertIn("removed skill a", result.stdout)

    def test_normal_mode_rejects_removed_agent(self):
        self.write("plugins/alpha/agents/reviewer.md", "agent\n")
        base = self.commit("add alpha agent")
        (self.root / "plugins/alpha/agents/reviewer.md").unlink()
        self.commit("remove alpha agent")
        result = self.run_script(CHECK, base)
        self.assertEqual(result.returncode, 1)
        self.assertIn("removed agent reviewer", result.stdout)

    def test_normal_mode_allows_removing_a_marked_stub(self):
        self.write("plugins/alpha/skills/a/SKILL.md", "Deprecated: use b.\n")
        base = self.commit("mark alpha stub")
        (self.root / "plugins/alpha/skills/a/SKILL.md").unlink()
        self.commit("remove alpha stub")
        result = self.run_script(CHECK, base)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("removed deprecated skill a", result.stdout)

    def test_normal_mode_rejects_removed_package(self):
        base = self.head()
        self.write_catalogs(["alpha", "delta"])
        self.commit("remove beta package")
        result = self.run_script(CHECK, base)
        self.assertEqual(result.returncode, 1)
        self.assertIn("beta: removed package", result.stdout)

    def test_normal_mode_allows_removing_a_marked_package(self):
        self.write("plugins/beta/README.md", "Deprecated: use alpha.\n")
        base = self.commit("mark beta deprecated")
        self.write_catalogs(["alpha", "delta"])
        self.commit("remove beta package")
        result = self.run_script(CHECK, base)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("beta: removed deprecated package", result.stdout)

    def test_release_mode_rejects_removed_skill(self):
        self.tag()
        (self.root / "plugins/alpha/skills/a/SKILL.md").unlink()
        self.commit("remove alpha skill")
        self.bump("alpha", "0.1.0", "0.1.1")
        self.commit(f"chore(release): {TODAY}")
        result = self.run_script(CHECK, "--release", BASE_TAG)
        self.assertEqual(result.returncode, 1)
        self.assertIn("removed skill a", result.stdout)

    def test_release_mode_accepts_manifest_change_with_bump(self):
        self.tag()
        path = "plugins/delta/.claude-plugin/plugin.json"
        self.write(path, self.read(path).replace(
            '"version": "0.1.0"', '"version": "0.1.1"').replace(
            '"name": "delta"', '"name": "delta",\n  "description": "Changed"'))
        self.write("plugins/delta/plugin.json", manifest("delta", "0.1.1"))
        self.write(".omp-plugin/marketplace.json",
                   self.edit_entry(".omp-plugin/marketplace.json", "delta", "0.1.0", "0.1.1"))
        self.commit(f"chore(release): {TODAY}")
        self.assertEqual(self.run_script(CHECK, "--release", BASE_TAG).returncode, 0)


if __name__ == "__main__":
    unittest.main()
