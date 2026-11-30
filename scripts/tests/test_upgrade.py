"""Exercise the upgrade check helpers and marketplace replacement."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

from check_plugins import Skill  # noqa: E402
from check_upgrade import (  # noqa: E402
    check_versions, extract, parse_claude_versions, parse_omp_versions,
    relevant_warnings, replace, wanted_skills,
)


class UpgradeHelperTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_parse_omp_versions_ignores_other_marketplaces(self):
        text = json.dumps({"marketplace": [
            {"id": "a@market", "entries": [{"version": "1.0.0"}]},
            {"id": "b@other", "entries": [{"version": "2.0.0"}]},
        ]})
        self.assertEqual(parse_omp_versions(text, "market"), {"a": "1.0.0"})

    def test_parse_claude_versions_keeps_the_marketplace_and_enabled(self):
        text = json.dumps([
            {"id": "a@market", "version": "1.0.0", "enabled": True},
            {"id": "b@market", "version": "2.0.0", "enabled": False},
            {"id": "c@other", "version": "3.0.0", "enabled": True},
        ])
        self.assertEqual(parse_claude_versions(text, "market"), {"a": "1.0.0"})

    def test_check_versions_reports_a_stale_install(self):
        result = check_versions("omp", {"a": "0.1.0"}, ["a"], {"a": "0.2.0"})
        self.assertFalse(result.ok)
        self.assertIn("0.1.0", result.detail)

    def test_relevant_warnings_reads_object_text(self):
        warnings = [
            {"skillPath": "/cache/sonsu-marketplace___git___0.1.6/skills/x/SKILL.md",
             "message": "bad frontmatter"},
            {"skillPath": "/cache/other/SKILL.md", "message": "other"},
        ]
        self.assertEqual(
            relevant_warnings(warnings, "sonsu-marketplace", ["git"]),
            ["/cache/sonsu-marketplace___git___0.1.6/skills/x/SKILL.md bad frontmatter"],
        )

    def test_wanted_skills_filters_plugins_and_qualifies_names(self):
        skills = [Skill("a", "one", Path("x"), "body"),
                  Skill("b", "two", Path("y"), "body")]
        self.assertEqual(wanted_skills(skills, ["a"], qualified=False), ["one"])
        self.assertEqual(wanted_skills(skills, ["a"], qualified=True), ["a:one"])

    def test_replace_copies_catalogs_and_plugins(self):
        old, new = self.root / "old", self.root / "new"
        for base in (old, new):
            for name in ("plugins", ".omp-plugin", ".agents", ".claude-plugin"):
                (base / name).mkdir(parents=True)
        (old / "plugins/old.txt").write_text("old", encoding="utf-8")
        (new / "plugins/new.txt").write_text("new", encoding="utf-8")
        (new / ".omp-plugin/marketplace.json").write_text("{}", encoding="utf-8")
        replace(old, new)
        self.assertTrue((old / "plugins/new.txt").is_file())
        self.assertFalse((old / "plugins/old.txt").exists())
        self.assertTrue((old / ".omp-plugin/marketplace.json").is_file())

    def test_extract_reads_a_git_revision(self):
        repo = self.root / "repo"
        repo.mkdir()
        (repo / "file.txt").write_text("content", encoding="utf-8")
        run = lambda *args: subprocess.run(["git", *args], cwd=repo, check=True,
                                           capture_output=True, text=True)
        run("init", "-b", "main")
        run("add", "-A")
        run("-c", "user.name=Test", "-c", "user.email=test@example.com",
            "commit", "-m", "base")
        target = self.root / "out"
        extract(repo, "HEAD", target)
        self.assertEqual((target / "file.txt").read_text(encoding="utf-8"), "content")


if __name__ == "__main__":
    unittest.main()
