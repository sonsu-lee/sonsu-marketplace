"""Exercise the wago nominalization detector from natural-japanese 1.6.5."""

from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/natural-japanese/scripts"
sys.path.insert(0, str(SCRIPTS))

import lint  # noqa: E402


def wago_findings(text):
    findings, _ = lint.run_lint(text, genre="tech", experimental=True)
    return [finding for finding in findings if finding.category == "wago_nominalization"]


class WagoNominalizationTests(unittest.TestCase):
    def test_kanji_paraphrase_of_wago_verb_is_reported(self):
        findings = wago_findings("# 見出し\n\n事実の確かめを丁寧に行う。\n")
        self.assertEqual(len(findings), 1)
        self.assertIn("事実の確かめ", findings[0].excerpt)

    def test_wago_verb_left_as_verb_is_not_reported(self):
        self.assertEqual(wago_findings("# 見出し\n\n事実を確かめてから報告する。\n"), [])


if __name__ == "__main__":
    unittest.main()
