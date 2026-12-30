"""Regression cases for recall."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import predalignfolio as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="recall"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class RecallTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("recall.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "recall.json"), "--json"]), 1)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_exact_recall(self):
        result = check(min_recall={"A": 0.5, "B": 1})
        self.assertTrue(result["ok"])
        audit = result["details"]["models"][0]["recall_audit"]
        self.assertEqual(audit["confusions"], [{"truth": "A", "predicted": "B", "count": 1}])
        self.assertEqual(audit["labels"][0]["support"], 2)

    def test_no_partial_scores(self):
        result = check(models=[{"id": "bad", "csv": "bad.csv"}, {"id": "ok", "csv": "pred.csv"}])
        self.assertEqual(result["summary"]["flagged_models"], 2)
        self.assertEqual(result["summary"]["recall_failures"], 1)
        self.assertIsNone(result["details"]["models"][0]["recall_audit"])

    def test_empty_class(self):
        result = check(labels=["A", "B", "C"], min_recall={"C": 0})
        audit = result["details"]["models"][0]["recall_audit"]
        self.assertEqual(audit["failed_labels"], ["C"])
        self.assertIsNone(audit["labels"][0]["recall"])

    def test_bad_floors(self):
        for value in (None, {}, [], {"A": True}, {"A": -1}, {"X": 1}, {"A": 1.01}):
            with self.assertRaises(ValueError):
                check(min_recall=value)

    def test_malformed_csv(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "truth.csv").write_text('id,label\n1,"A', encoding="utf8")
            with self.assertRaisesRegex(ValueError, "malformed CSV"):
                tool.analyze(load(), root)
