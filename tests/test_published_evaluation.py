"""Audit published evidence without models, credentials, or network requests."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean
import unittest


ROOT = Path(__file__).resolve().parents[1] / "evaluation/release-2026-12"


def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


class PublishedEvaluationTests(unittest.TestCase):
    def test_artifacts_match_published_fingerprints(self):
        manifest = json.loads((ROOT / "artifact-manifest.json").read_text(encoding="utf-8"))
        for relative, expected in manifest["files_sha256_lf"].items():
            with self.subTest(file=relative):
                actual = sha256((ROOT / relative).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                self.assertEqual(actual, expected)

    def test_original_metric_counts_and_means_match_raw_scores(self):
        scores = read_rows(ROOT / "original/scores.jsonl")
        self.assertEqual(len(scores), len({(r["id"], r["metric"]) for r in scores}))
        summary = json.loads((ROOT / "original/summary.json").read_text(encoding="utf-8"))
        for name, reported in summary["metric_summary"].items():
            observed = [r["score"] for r in scores if r["metric"] == name and r["status"] == "scored"]
            self.assertEqual(len(observed), reported["scored_units"])
            self.assertAlmostEqual(mean(observed), reported["mean_over_scored_units"])

    def test_updated_metrics_use_the_updated_capture(self):
        capture = sha256((ROOT / "updated/capture.jsonl").read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        for name in ("judge-protocol.json", "monitoring-protocol.json"):
            protocol = json.loads((ROOT / "updated" / name).read_text(encoding="utf-8"))
            self.assertEqual(capture, protocol["capture_sha256_lf"])

    def test_mixed_diagnostic_does_not_drop_failed_cases(self):
        report = json.loads((ROOT / "updated/mixed-diagnostics.json").read_text(encoding="utf-8"))
        selected = report["without_provider_diagnostic"]
        failed = report["provider_diagnostic_cases"]
        self.assertEqual(selected["count"] + failed["count"], report["all_mixed"]["count"])
        pooled = (selected["mean"] * selected["count"] + failed["mean"] * failed["count"]) / report["all_mixed"]["count"]
        self.assertAlmostEqual(pooled, report["all_mixed"]["mean"])

    def test_incomplete_monitoring_is_not_reported_as_complete(self):
        summary = json.loads((ROOT / "updated/monitoring-summary.json").read_text(encoding="utf-8"))
        counts = Counter(r["metric"] for r in read_rows(ROOT / "updated/monitoring-scores.jsonl") if r["status"] == "scored")
        for name, metric in summary["metrics"].items():
            self.assertEqual(counts[name], metric["scored"])
        complete = all(m["scored"] == m["eligible"] for m in summary["metrics"].values())
        self.assertEqual(summary["complete"], complete)

    def test_prospective_inputs_and_first_attempts_match_the_frozen_set(self):
        folder = ROOT.parent / "prospective-v1"
        manifest = json.loads((folder / "artifact-manifest.json").read_text(encoding="utf-8"))
        for name, expected in manifest["files_sha256_lf"].items():
            self.assertEqual(sha256((folder / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest(), expected)
        questions = json.loads((folder / "cases.json").read_text(encoding="utf-8"))["cases"]
        captured = read_rows(folder / "capture.jsonl")
        self.assertEqual([r["id"] for r in captured], [q["id"] for q in questions])
        self.assertEqual(len(captured), len({r["id"] for r in captured}))
        self.assertEqual([r["input"] for r in captured], [q["question"] for q in questions])

    def test_prospective_summary_retains_all_reviewed_cases(self):
        folder = ROOT.parent / "prospective-v1"
        review = json.loads((folder / "review.json").read_text(encoding="utf-8"))["cases"]
        summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(dict(Counter(r["grade"] for r in review)), summary["grades"])
        self.assertEqual(sum(summary["grades"].values()), summary["cases"])
        self.assertEqual(len(review), summary["cases"])
        self.assertTrue(summary["complete"])


if __name__ == "__main__":
    unittest.main()
