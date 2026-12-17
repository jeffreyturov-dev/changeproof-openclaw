#!/usr/bin/env python3
import copy
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/changeproof/scripts/changeproof.py"
DEMO = ROOT / "demo"
RELEASE_ID = "@acme/invoices@3.0.0"


class ChangeProofTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="changeproof-test-")
        self.base = Path(self.temp.name)
        self.demo = self.base / "demo"
        shutil.copytree(DEMO, self.demo, ignore=shutil.ignore_patterns("work"))
        self.work = self.demo / "work"
        self.work.mkdir()
        shutil.copyfile(self.demo / "state.initial.json", self.work / "state.json")

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, *args, expected=0):
        result = subprocess.run(["python3", str(SCRIPT), *map(str, args)], text=True,
                                capture_output=True, cwd=ROOT, timeout=20)
        self.assertEqual(expected, result.returncode, msg=f"stdout={result.stdout}\nstderr={result.stderr}")
        return json.loads(result.stdout)

    def scan(self, output="scan.json"):
        return self.run_cli("scan", "--releases", self.demo / "releases.json", "--state",
                            self.work / "state.json", "--out", self.work / output)

    def check(self):
        return self.run_cli("check", "--scan", self.work / "scan.json", "--release-id", RELEASE_ID,
                            "--out-dir", self.work / "evidence")

    def evidence_path(self):
        matches = list((self.work / "evidence").glob("*.json"))
        self.assertEqual(1, len(matches))
        return matches[0]

    def test_demo_detects_exact_consumer_impacts_and_renders(self):
        scanned = self.scan()
        self.assertEqual(1, scanned["new"])
        self.assertEqual(1, scanned["duplicates"])
        checked = self.check()
        self.assertEqual("action_required", checked["status"])
        evidence = json.loads(self.evidence_path().read_text())
        self.assertEqual({
            "CP001_USED_OPERATION_REMOVED",
            "CP002_USED_RESPONSE_PROPERTY_REMOVED",
            "CP003_USED_REQUEST_NOW_REQUIRED",
        }, {item["rule"] for item in evidence["findings"]})
        self.assertEqual(64, len(evidence["digests"]["before_sha256"]))
        rendered = self.run_cli("render", "--scan", self.work / "scan.json", "--evidence-dir",
                                self.work / "evidence", "--out", self.work / "report.md")
        self.assertEqual(1, rendered["action_required"])
        report = (self.work / "report.md").read_text()
        self.assertIn("CP002_USED_RESPONSE_PROPERTY_REMOVED", report)
        self.assertIn("not a guarantee", report)

    def test_record_is_persistent_and_second_scan_deduplicates(self):
        self.scan()
        self.check()
        evidence = self.evidence_path()
        recorded = self.run_cli("record", "--state", self.work / "state.json", "--scan",
                                self.work / "scan.json", "--release-id", RELEASE_ID, "--evidence",
                                evidence, "--decision", "triaged", "--note", "Migration required.")
        self.assertEqual(2, recorded["processed"])
        status = self.run_cli("status", "--state", self.work / "state.json")
        self.assertEqual(2, status["processed"])
        self.assertEqual(1, status["decisions"]["triaged"])
        second = self.scan("scan-after.json")
        self.assertEqual(0, second["new"])
        self.assertEqual(2, second["duplicates"])
        duplicate_record = self.run_cli("record", "--state", self.work / "state.json", "--scan",
                                        self.work / "scan.json", "--release-id", RELEASE_ID, "--evidence",
                                        evidence, "--decision", "triaged", "--note", "Duplicate", expected=2)
        self.assertIn("already processed", duplicate_record["error"])

    def test_render_fails_closed_when_evidence_is_missing(self):
        self.scan()
        result = self.run_cli("render", "--scan", self.work / "scan.json", "--evidence-dir",
                              self.work / "evidence", "--out", self.work / "report.md", expected=2)
        self.assertFalse(result["ok"])
        self.assertFalse((self.work / "report.md").exists())

    def test_spec_escape_returns_actionable_error(self):
        releases = json.loads((self.demo / "releases.json").read_text())
        releases["releases"] = [releases["releases"][0]]
        releases["releases"][0]["after"] = "../../outside.json"
        (self.demo / "releases.json").write_text(json.dumps(releases))
        self.scan()
        result = self.run_cli("check", "--scan", self.work / "scan.json", "--release-id", RELEASE_ID,
                              "--out-dir", self.work / "evidence", expected=2)
        self.assertIn("escapes", result["error"])

    def test_type_change_is_detected_without_other_findings(self):
        after = json.loads((self.demo / "after.openapi.json").read_text())
        schema = after["paths"]["/v1/invoices"]["post"]["responses"]["200"]["content"]["application/json"]["schema"]
        schema["properties"]["amount"] = {"type": "string"}
        schema["required"].append("amount")
        (self.demo / "after.openapi.json").write_text(json.dumps(after))
        releases = json.loads((self.demo / "releases.json").read_text())
        releases["releases"] = [releases["releases"][0]]
        releases["releases"][0]["usage"] = {
            "operations": ["POST /v1/invoices"],
            "response_properties": ["/paths/~1v1~1invoices/post/responses/200/content/application/json/schema/properties/amount"],
            "request_properties": ["customer_id"],
        }
        (self.demo / "releases.json").write_text(json.dumps(releases))
        self.scan()
        self.check()
        evidence = json.loads(self.evidence_path().read_text())
        self.assertEqual(["CP004_USED_RESPONSE_TYPE_CHANGED"], [item["rule"] for item in evidence["findings"]])

    def test_empty_scan_renders_empty_report_without_inventing_evidence(self):
        state = json.loads((self.work / "state.json").read_text())
        prior = state["processed"][next(iter(state["processed"]))]
        state["processed"][RELEASE_ID] = {**prior, "release_id": RELEASE_ID}
        (self.work / "state.json").write_text(json.dumps(state))
        result = self.scan()
        self.assertEqual(0, result["new"])
        rendered = self.run_cli("render", "--scan", self.work / "scan.json", "--evidence-dir",
                                self.work / "evidence", "--out", self.work / "report.md")
        self.assertEqual(0, rendered["releases"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
