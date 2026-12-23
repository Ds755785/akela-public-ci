from __future__ import annotations

import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout
from pathlib import Path

from scripts.ecosystem_supervisor import (
    _aggregate_status,
    audit_many,
    doctor,
    parse_project_spec,
    validate_report_destination,
    write_json_private,
    _git_snapshot,
    main,
)


class EcosystemSupervisorTests(unittest.TestCase):
    def test_parse_project_spec(self):
        name, path = parse_project_spec("demo=~/demo")
        self.assertEqual(name, "demo")
        self.assertTrue(path.is_absolute())

    def test_parse_project_spec_rejects_bad_values(self):
        for value in ("demo", "=path", "name="):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_project_spec(value)

    def test_aggregate_status_prioritises_fail(self):
        self.assertEqual(_aggregate_status(["PASS", "REVIEW", "FAIL"]), "FAIL")

    def test_aggregate_status_reports_missing_as_partial(self):
        self.assertEqual(_aggregate_status(["PASS", "NOT_FOUND"]), "PARTIAL")

    def test_audit_many_marks_missing_without_crashing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            existing = root / "demo"
            existing.mkdir()
            (existing / "okay.py").write_text("print('ok')\n", encoding="utf-8")
            result = audit_many([("demo", existing), ("missing", root / "missing")])
            self.assertEqual(result["status"], "PARTIAL")
            self.assertEqual(result["summary"]["pass"], 1)
            self.assertEqual(result["summary"]["not_found"], 1)
            self.assertFalse(result["safety"]["project_tests_run"])

    def test_audit_many_preserves_review_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "demo"
            project.mkdir()
            (project / ".env").write_text("DO_NOT_READ_SENTINEL\n", encoding="utf-8")
            result = audit_many([("demo", project)])
            self.assertEqual(result["status"], "REVIEW")
            self.assertNotIn("DO_NOT_READ_SENTINEL", json.dumps(result))

    def test_doctor_is_read_only_and_does_not_read_git_remotes(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / "akela-manager").mkdir()
            report = doctor(home)
            self.assertEqual(report["mode"], "READ_ONLY_LOCAL_DOCTOR")
            self.assertFalse(report["environment_values_read"])
            self.assertFalse(report["git_remote_urls_read"])
            self.assertFalse(report["project_code_executed"])
            self.assertEqual(report["projects"][1]["status"], "NOT_FOUND")
    def test_report_destination_must_be_outside_project_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "private-project"
            project.mkdir()
            with self.assertRaises(ValueError):
                validate_report_destination(project / "report.json", [("private-project", project)])
            self.assertEqual(validate_report_destination(root / "report.json", [("private-project", project)]), root / "report.json")
    def test_git_snapshot_reports_only_tracked_sensitive_filenames(self):
        if shutil.which("git") is None:
            self.skipTest("git is not installed")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", str(root)], check=True, capture_output=True)
            (root / ".env").write_text("SYNTHETIC_NOT_A_REAL_SECRET", encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "add", ".env"], check=True, capture_output=True)
            report = _git_snapshot(root)
            self.assertEqual(report["tracked_sensitive_paths"], [".env"])
            self.assertNotIn("SYNTHETIC_NOT_A_REAL_SECRET", json.dumps(report))



    def test_doctor_cli_runs_as_a_direct_script(self):
        root = Path(__file__).resolve().parents[1]
        script = root / "scripts" / "ecosystem_supervisor.py"
        result = subprocess.run(
            [sys.executable, str(script), "doctor"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["mode"], "READ_ONLY_LOCAL_DOCTOR")

    def test_audit_cli_writes_private_report_exactly_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "demo"
            project.mkdir()
            (project / "okay.py").write_text("value = 1\\n", encoding="utf-8")
            target = root / "private" / "report.json"
            with patch("scripts.ecosystem_supervisor.write_json_private", wraps=write_json_private) as writer:
                with redirect_stdout(io.StringIO()):
                    code = main(["audit-all", "--project", f"demo={project}", "--output", str(target)])
            self.assertEqual(code, 0)
            self.assertEqual(writer.call_count, 1)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["status"], "PASS")

    def test_private_json_report_is_valid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "private" / "report.json"
            report = {"status": "PASS", "items": [1, 2, 3]}
            write_json_private(report, target)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8")), report)
            self.assertTrue(target.exists())


if __name__ == "__main__":
    unittest.main()
