"""Exercise the reading-load sentence-in-parentheses detector."""

from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/natural-japanese/scripts"
sys.path.insert(0, str(SCRIPTS))

import lint  # noqa: E402


class SentenceInParenTests(unittest.TestCase):
    def test_sentence_inside_parentheses_is_reported(self):
        text = "# 見出し\n\n会議は10時から始まる(参加者は総務の木村さんが手配。利用料は無料)。\n"
        findings = lint.detect_sentence_in_paren(text)
        self.assertEqual([finding.category for finding in findings], ["sentence_in_paren"])
        self.assertEqual(findings[0].line, 3)

    def test_nested_list_item_is_reported(self):
        text = "# 見出し\n\n- 手順\n    - 補足(担当は木村さん。費用は無料)。\n"
        findings = lint.detect_sentence_in_paren(text)
        self.assertEqual([finding.category for finding in findings], ["sentence_in_paren"])

    def test_fenced_example_is_not_reported(self):
        text = "# 見出し\n\n```\n会議は10時から始まる(木村さんが手配。利用料は無料)。\n```\n"
        self.assertEqual(lint.detect_sentence_in_paren(text), [])

    def test_nested_fence_example_is_not_reported(self):
        text = "# 見出し\n\n````md\n```\n例(木村さんが手配。無料)。\n```\n````\n"
        self.assertEqual(lint.detect_sentence_in_paren(text), [])

    def test_tilde_fence_with_backtick_line_is_not_reported(self):
        text = "# 見出し\n\n~~~\n```\n例(木村さんが手配。無料)。\n```\n~~~\n"
        self.assertEqual(lint.detect_sentence_in_paren(text), [])

    def test_unclosed_comment_inside_fence_does_not_hide_body(self):
        text = "# 見出し\n\n```\n<!--\n```\n\n本文(木村さんが手配。無料)。\n"
        findings = lint.detect_sentence_in_paren(text)
        self.assertEqual([finding.category for finding in findings], ["sentence_in_paren"])


if __name__ == "__main__":
    unittest.main()
