"""Exercise the calques candidate detector."""

from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/natural-japanese/scripts"
sys.path.insert(0, str(SCRIPTS))

import calques  # noqa: E402


class CalquesTests(unittest.TestCase):
    def test_place_metaphor_noun_is_reported(self):
        text = "# 見出し\n\n利用の入口を用意する。\n"
        candidates = [item for item in calques.find_candidates(text) if item["word"] == "入口"]
        self.assertEqual([(item["kind"]) for item in candidates], ["place"])

    def test_code_fence_and_inline_code_are_not_scanned(self):
        text = "`入口`はコード上の名前だ。\n\n```\n入口\n```\n"
        candidates = [item for item in calques.find_candidates(text) if item["word"] == "入口"]
        self.assertEqual(candidates, [])

    def test_nested_fence_example_is_not_a_candidate(self):
        text = "# 見出し\n\n````\n```\n入口を使う。\n```\n````\n"
        self.assertEqual(calques.find_candidates(text), [])

    def test_mermaid_diagram_text_is_scanned(self):
        text = "# 見出し\n\n```mermaid\ngraph TD\n  入口-->出口\n```\n"
        words = [item["word"] for item in calques.find_candidates(text)]
        self.assertEqual(words, ["入口", "出口"])


if __name__ == "__main__":
    unittest.main()
