"""Check the skill routing table against the catalog's skills."""

from pathlib import Path
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

from check_plugins import Skill, check_routing  # noqa: E402

TABLE = Path("plugins/development/skills/working-on-tasks/references/routing.md")


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.skills = [Skill("p", "alpha", Path("x"), ""),
                       Skill("p", "beta", Path("x"), "")]

    def write_table(self, *rows):
        path = self.root / TABLE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "| Skill | Plugin | Use when | Loads |\n| --- | --- | --- | --- |\n"
            + "".join(f"{row}\n" for row in rows),
            encoding="utf-8",
        )

    def test_missing_table_fails(self):
        result = check_routing(self.root, self.skills)
        self.assertFalse(result.ok)
        self.assertIn("not found", result.detail)
        self.assertEqual(result.check, "routing")

    def test_every_skill_listed_once_passes(self):
        self.write_table("| `alpha` | p | when | auto |",
                         "| `beta` | p | when | auto |")
        result = check_routing(self.root, self.skills)
        self.assertTrue(result.ok)
        self.assertEqual(result.detail, "")
        self.assertEqual(result.check, "routing")

    def test_skill_without_row_fails(self):
        self.write_table("| `alpha` | p | when | auto |")
        result = check_routing(self.root, self.skills)
        self.assertFalse(result.ok)
        self.assertIn("beta found 0x", result.detail)

    def test_row_without_skill_fails(self):
        self.write_table("| `alpha` | p | when | auto |",
                         "| `beta` | p | when | auto |",
                         "| ghost | p | when | auto |")
        result = check_routing(self.root, self.skills)
        self.assertFalse(result.ok)
        self.assertIn("ghost", result.detail)

    def test_row_with_wrong_plugin_fails(self):
        self.write_table("| `alpha` | q | when | auto |",
                         "| `beta` | p | when | auto |")
        result = check_routing(self.root, self.skills)
        self.assertFalse(result.ok)
        self.assertIn("alpha: plugin q, expected p", result.detail)

    def test_unparsed_table_row_fails(self):
        self.write_table("| `alpha` | p | when | auto |",
                         "| `beta` | p | when | auto |",
                         "| `ghost` | — | when | request |")
        result = check_routing(self.root, self.skills)
        self.assertFalse(result.ok)
        self.assertIn("line 5", result.detail)

    def test_duplicate_row_fails(self):
        self.write_table("| `alpha` | p | when | auto |",
                         "| `beta` | p | when | auto |",
                         "| `beta` | p | when | auto |")
        result = check_routing(self.root, self.skills)
        self.assertFalse(result.ok)
        self.assertIn("beta found 2x", result.detail)


if __name__ == "__main__":
    unittest.main()
