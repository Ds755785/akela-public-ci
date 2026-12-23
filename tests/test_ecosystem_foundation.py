from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.ecosystem_foundation import (
    audit_project,
    build_dashboard,
    deployment_readiness,
    format_telegram_report,
    route_task,
)


class EcosystemFoundationTests(unittest.TestCase):
    def test_audit_skips_secret_named_files_and_never_reads_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.py").write_text("print('safe')\n", encoding="utf-8")
            (root / ".env").write_text("SENSITIVE_SENTINEL_DO_NOT_READ\n", encoding="utf-8")
            result = audit_project(str(root))
            self.assertEqual(result["status"], "REVIEW")
            self.assertTrue(any(x["rule"] == "SENSITIVE_FILENAME" for x in result["findings"]))
            self.assertNotIn("SENSITIVE_SENTINEL_DO_NOT_READ", json.dumps(result))

    def test_audit_detects_python_syntax_without_executing_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bad.py").write_text("def nope(:\n    pass\n", encoding="utf-8")
            result = audit_project(str(root))
            self.assertEqual(result["status"], "FAIL")
            self.assertTrue(any(x["rule"] == "PYTHON_SYNTAX" for x in result["findings"]))

    def test_router_adds_test_engineer_for_code_work(self):
        plan = route_task("Implement a new Python feature and fix its code")
        self.assertEqual(plan["mode"], "PLAN_ONLY")
        self.assertIn("software_engineer", plan["selected_roles"])
        self.assertIn("test_engineer", plan["selected_roles"])
        self.assertFalse(plan["execution_started"])

    def test_telegram_report_redacts_secrets_and_never_claims_send(self):
        fake = "gh" + "p_" + "A" * 36
        report = format_telegram_report({"project": "demo", "status": "PASS", "checks": [{"name": "sample", "status": "PASS", "detail": fake}]})
        self.assertNotIn(fake, report)
        self.assertIn("[REDACTED]", report)
        self.assertIn("no Telegram message was sent", report)

    def test_deployment_gate_blocks_missing_approval_and_rollback(self):
        result = deployment_readiness({"git_clean": True, "backup_verified": True, "tests_passed": True, "security_scan_passed": True, "owner_approved": False, "commit_sha": "a" * 40})
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("owner_approved", result["missing_gates"])
        self.assertIn("rollback_plan", result["missing_gates"])
        self.assertFalse(result["deploy_executed"])

    def test_deployment_gate_only_marks_ready_after_all_checks(self):
        result = deployment_readiness({"git_clean": True, "backup_verified": True, "tests_passed": True, "security_scan_passed": True, "owner_approved": True, "commit_sha": "b" * 40, "rollback_plan": "revert commit and restore tested backup"})
        self.assertEqual(result["status"], "READY_FOR_HUMAN_DEPLOY_STEP")
        self.assertFalse(result["deploy_executed"])

    def test_router_redacts_google_and_generic_secret_assignments(self):
        google_key = "AIza" + ("A" * 35)
        generic_assignment = "API_KEY=" + ("B" * 32)
        plan = route_task(f"Review integration {google_key} and {generic_assignment}")
        rendered = json.dumps(plan)
        self.assertNotIn(google_key, rendered)
        self.assertNotIn("B" * 32, rendered)
        self.assertGreaterEqual(rendered.count("[REDACTED]"), 2)

    def test_exact_synthetic_github_token_fixture_is_not_a_live_secret_finding(self):
        synthetic = "ghp_" + "abcdefghijklmnopqrstuvwxyz123456"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tests").mkdir()
            (root / "tests" / "test_fixture.py").write_text(
                'secret = "' + synthetic + '"\n', encoding="utf-8"
            )
            self.assertEqual(audit_project(str(root))["status"], "PASS")

    def test_same_token_shape_in_application_file_still_fails(self):
        synthetic = "ghp_" + "abcdefghijklmnopqrstuvwxyz123456"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text(
                'TOKEN = "' + synthetic + '"\n', encoding="utf-8"
            )
            result = audit_project(str(root))
            self.assertEqual(result["status"], "FAIL")
            self.assertTrue(any(x["rule"] == "GITHUB_TOKEN" for x in result["findings"]))

    def test_secret_assignment_embedded_in_test_string_is_not_assignment(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "test_patch_review.py").write_text(
                'added_line = "+" + "api" + "_key = " + repr(token)\n', encoding="utf-8"
            )
            self.assertEqual(audit_project(str(root))["status"], "PASS")

    def test_direct_secret_assignment_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            assignment = "API" + chr(95) + "KEY = " + chr(34) + ("A" * 32) + chr(34) + chr(10)
            (root / "settings.py").write_text(assignment, encoding="utf-8")
            result = audit_project(str(root))
            self.assertEqual(result["status"], "FAIL")
            self.assertTrue(any(x["rule"] == "GENERIC_SECRET_ASSIGNMENT" for x in result["findings"]))

    def test_dashboard_escapes_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "status.html"
            build_dashboard({"project": "<demo>", "checks": [{"name": "<script>", "status": "PASS"}]}, str(destination))
            page = destination.read_text(encoding="utf-8")
            self.assertNotIn("<script>", page)
            self.assertIn("&lt;script&gt;", page)


if __name__ == "__main__":
    unittest.main()
