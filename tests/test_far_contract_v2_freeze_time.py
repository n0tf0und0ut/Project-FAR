import json
from pathlib import Path
import unittest

from mechanization.far_mechanization import contract_v2_errata1, contract_v2_strict_v11 as current

FIXTURES = Path(__file__).resolve().parents[1] / "conformance/far-ir-2.0"


def fixture(name, stamp):
    result = json.loads((FIXTURES / name).read_text())
    result["freeze"]["frozen_at"] = stamp
    return result


class FreezeTimeTests(unittest.TestCase):
    def test_current_range_and_known_utc_insertions(self):
        for stamp, is_valid in (
            ("2027-01-01T00:00:00+23:59", True),
            ("2027-01-01T00:00:00+00:60", False),
            ("2027-01-01T00:00:00-12:99", False),
            ("2027-01-01T00:00:00+24:00", False),
            ("2016-12-31T23:59:60Z", True),
            ("2017-01-01T00:59:60.1234+01:00", True),
            ("2017-01-01T00:58:60+01:00", False),
            ("2018-12-31T23:59:60Z", False),
        ):
            with self.subTest(stamp=stamp):
                document = fixture("valid-factorization.json", stamp)
                result = current.validate_contract(document)
                self.assertEqual(result.success, is_valid)
                self.assertEqual([d.code for d in result.diagnostics], [] if is_valid else ["FREEZE_TIME_INVALID"])
                self.assertEqual(document["freeze"]["frozen_at"], stamp)

    def test_historical_verifier_is_unchanged_and_current_stage_order_preserved(self):
        document = fixture("valid-factorization.json", "2027-01-01T00:00:00+00:60")
        self.assertTrue(contract_v2_errata1.validate_contract(document).success)
        document = fixture("invalid-factorization.json", "2027-01-01T00:00:00+00:60")
        document["freeze"]["contract_sha256"] = "0" * 64
        result = current.validate_contract(document)
        self.assertEqual([d.code for d in result.diagnostics], ["FREEZE_TIME_INVALID", "FREEZE_HASH_MISMATCH"])
