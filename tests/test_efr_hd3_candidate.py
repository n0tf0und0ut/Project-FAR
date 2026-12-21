"""Synthetic regression controls only; not EFR field-study evidence."""
import hashlib
import json
import unittest
from itertools import product

from tools import efr_bounded_checker_candidate as checker
from tools import efr_hd2_allocation as alloc
from tools import efr_hd3_analysis_candidate as analysis


def tables(representations, behaviors):
    return {
        name: [{"case_id": str(i), "value": value} for i, value in enumerate(values)]
        for name, values in (("representation", representations), ("required_behavior", behaviors))
    }


def analyze_control(positive, invalid=False):
    cases = [
        {"id": f"C{i:03}", "domain": d, "class": c}
        for i, (d, c, _) in enumerate(product(alloc.DOMAINS, alloc.CLASSES, range(10)))
    ]
    classes = {case["id"]: case["class"] for case in cases}
    design = {"test_id": "EFR-HD2", "reviewers": [f"R{i:02}" for i in range(60)], "cases": cases}
    raw = json.dumps(design).encode()
    digest = hashlib.sha256(raw).hexdigest()
    ratings, seen = [], {}
    for row in alloc.allocate(raw, digest)["allocation"]:
        for arm in alloc.ARMS:
            for case in row["tasks"][arm]:
                truth = classes[case]
                key = arm, case
                index = seen.get(key, 0)
                seen[key] = index + 1
                if positive:
                    answer = truth
                    witness = arm == "far" or index >= 3
                else:
                    answer = "material_loss" if arm == "far" or (truth == "preservation" and index < 3) else truth
                    witness = answer == truth
                ratings.append({"reviewer_id": row["reviewer_id"], "case_id": case, "arm": arm,
                                "decision": answer, "witness_valid": witness})
    if invalid:
        ratings[0]["witness_valid"] = 1
    report = {"test_id": "EFR-HD3", "input_manifest_sha256": digest, "ratings": ratings}
    sealed = json.dumps(report).encode()
    return analysis.analyze(raw, digest, sealed, hashlib.sha256(sealed).hexdigest(), resamples=100)


class EFRHD3CandidateTests(unittest.TestCase):
    def test_all_small_tables_match_exhaustive_pair_oracle(self):
        for labels in product(range(3), repeat=4):
            result = checker.check(tables([0, 1, 0, 1], labels))
            expected = int(labels[0] != labels[2]) + int(labels[1] != labels[3])
            self.assertEqual(result["conflicting_pairs"], expected)
            self.assertEqual(result["result"] == "INCONSISTENT", bool(expected))

    def test_dense_groups_and_display_cap(self):
        dense = checker.check(tables(["same"] * 1000, [0, 1] * 500))
        self.assertEqual(dense["conflicting_pairs"], 250_000)
        self.assertEqual(len(dense["evidence"]), 1)
        many = checker.check(tables([i // 2 for i in range(42)], [0, 1] * 21))
        self.assertEqual(many["conflicting_groups"], 21)
        self.assertEqual(len(many["evidence"]), 20)
        self.assertEqual(many["evidence_groups_not_displayed"], 1)

    def test_old_false_win_now_fails(self):
        result = analyze_control(False)
        self.assertEqual(result["numerical_disposition"], "NUMERICAL_GATES_FAIL")
        self.assertEqual(result["observations"]["far"]["witnessed_correctness"], "1/2")
        self.assertEqual(result["observations"]["checker"]["witnessed_correctness"], "3/4")
        self.assertEqual(result["observations"]["far"]["false_reject"], "1")

    def test_true_witnessed_gain_control_passes(self):
        result = analyze_control(True)
        self.assertEqual(result["numerical_disposition"], "NUMERICAL_GATES_PASS")
        self.assertTrue(result["full_protocol_validity_still_required"])

    def test_nonboolean_witness_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "witness"):
            analyze_control(False, invalid=True)
