"""Preserve canonical v1 bytes and isolation under prepared-reference comparison."""
import copy
import json
from pathlib import Path
import random
import tempfile
import unittest

from mechanization.far_mechanization import compare_adjudication as far


def package(name, claims=3):
    return {"schema": far.PACKAGE_SCHEMA, "package_id": name, "subject_id": "test",
            "claims": [{"claim_id": str(i), "statement": 'quote"\\newline\nsnow☃',
                        "status": "observed", "support": ["e✓", "second"], "assumptions": [],
                        "contradicts": ["0"] if i else [], "boundaries": ["bounded"]}
                       for i in range(claims)], "boundaries": ["contract"], "metadata": {}}


class BatchTests(unittest.TestCase):
    def test_normalized_encoder_equivalence(self):
        rng = random.Random(57)
        values = [0, 2**91, True, False, -0.0, 1e-99, -1e100, None, "", "𐍈☕\u0000\r\t"]
        for i in range(120):
            data = package(f"pkg-{i}", 1 + i % 9)
            rng.shuffle(data["claims"])
            data["metadata"] = {f'k"{j}\n': v for j, v in enumerate(rng.sample(values, i % len(values)))}
            data["boundaries"] = [] if i % 2 else ['alpha☕', 'β', '\u0000']
            normalized = far.normalize_package(data)
            self.assertEqual(far._normalized_package_bytes(normalized), far.canonical_json_bytes(normalized))
            reports=list(far.compare_against(package("left"),[data]))
            self.assertEqual(far.comparison_reports_bytes(reports),far.canonical_json_bytes(reports))

    def test_reports_independent_and_in_input_order(self):
        reference = package("left")
        candidates = [package("right-2", 2), package("right-1", 1)]
        expected = [far.compare_packages(reference, candidate) for candidate in candidates]
        iterator = far.compare_against(reference, candidates)
        first = next(iterator)
        self.assertEqual(first, expected[0])
        first["findings"][0]["left"]["support"].append("external mutation")
        reference["claims"][0]["support"].append("raw input mutation")
        self.assertEqual(next(iterator), expected[1])

    def test_bad_candidate_and_same_package_are_rejected(self):
        reference = package("left")
        bad = package("bad")
        bad["claims"][0]["support"] = [False]
        with self.assertRaisesRegex(far.InterfaceError, r"package.claims\[0\].support\[0\] must be a string"):
            list(far.compare_against(reference, [bad]))
        with self.assertRaisesRegex(far.InterfaceError, "two distinct"):
            list(far.compare_against(reference, [copy.deepcopy(reference)]))

    def test_cli_batch_array_matches_individual_reports(self):
        r, c = package("left"), [package("right")]
        with tempfile.TemporaryDirectory() as temp:
            a, b, out = (Path(temp)/n for n in ("ref", "input", "output"))
            a.write_text(json.dumps(r), encoding="utf-8")
            b.write_text(json.dumps(c), encoding="utf-8")
            self.assertEqual(far.main(["compare-batch", str(a), str(b), "--output-file", str(out)]), 0)
            self.assertEqual(out.read_bytes(), far.canonical_json_bytes([far.compare_packages(r, c[0])]))
