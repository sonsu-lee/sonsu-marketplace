"""Exercise the 하였체 register gate after the drifted-verb fix."""

from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/humanize-korean/scripts"
sys.path.insert(0, str(SCRIPTS))

import checks  # noqa: E402


def codes(original, output):
    return {failure.code for failure in checks.check_register(original, output)}


class HayeotRegisterTests(unittest.TestCase):
    def test_clause_split_in_pure_hayeot_text_is_not_injection(self):
        original = "대법원은 처리자의 결합 수단을 확인하고, 그 판단 기준을 명시하였다."
        split = "대법원은 처리자의 결합 수단을 확인하였다. 그 판단 기준도 명시하였다."
        self.assertEqual(codes(original, split), set())

    def test_tense_change_in_pure_hayeot_text_is_injection(self):
        original = "위원회는 안건을 의결하였다. 결과를 공개한다."
        out = "위원회는 안건을 의결하였다. 결과를 공개하였다."
        self.assertIn("hayeot_injection", codes(original, out))

    def test_clause_split_in_haess_text_is_injection(self):
        original = "대법원은 결합 수단을 확인하고 판단 기준을 명시했다."
        split = "대법원은 결합 수단을 확인하였다. 판단 기준을 명시했다."
        self.assertIn("hayeot_injection", codes(original, split))

    def test_hayeot_added_to_tenseless_text_is_injection(self):
        self.assertIn("hayeot_injection",
                      codes("위원회는 안건을 의결한다.", "위원회는 안건을 의결하였다."))

    def test_mixed_register_stays_strict(self):
        original = "위원회는 안건을 검토했다. 결과는 확인하고 공개하였다."
        out = "위원회는 안건을 검토했다. 결과는 확인하였다. 이후 공개하였다."
        self.assertIn("hayeot_injection", codes(original, out))


if __name__ == "__main__":
    unittest.main()
