"""Unit tests for the public safety scanner; all samples are synthetic."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.public_safety_scan import scan_file


class SafetyScannerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_clean_file_has_no_findings(self) -> None:
        path = self.root / "clean.txt"
        path.write_text("API_KEY=REPLACE_WITH_TEST_VALUE\nhello world\n", encoding="utf-8")
        self.assertEqual(scan_file(path), [])

    def test_synthetic_github_token_is_detected_without_echoing_value(self) -> None:
        path = self.root / "sample.txt"
        synthetic = "gh" + "p_" + ("A" * 36)
        path.write_text("example = " + synthetic + "\n", encoding="utf-8")
        findings = scan_file(path)
        self.assertEqual(findings, [(1, "GITHUB_TOKEN")])
        self.assertNotIn(synthetic, repr(findings))

    def test_provider_and_cloud_credential_patterns_are_detected(self) -> None:
        path = self.root / "providers.txt"
        samples = [
            "aws=" + "AKIA" + ("A" * 16),
            "google=" + "AIza" + ("A" * 35),
            "telegram=" + ("12345678" + ":" + ("A" * 36)),
            "openai=" + "sk-" + ("A" * 36),
            "password=" + ("A" * 30),
        ]
        path.write_text("\n".join(samples) + "\n", encoding="utf-8")
        self.assertEqual(
            scan_file(path),
            [
                (1, "AWS_ACCESS_KEY"),
                (2, "GOOGLE_API_KEY"),
                (3, "TELEGRAM_BOT_TOKEN"),
                (4, "OPENAI_STYLE_SECRET"),
                (5, "GENERIC_SECRET_ASSIGNMENT"),
            ],
        )

    def test_private_key_header_is_detected(self) -> None:
        path = self.root / "key.txt"
        synthetic_header = "-----BEGIN " + "PRIVATE KEY-----"
        path.write_text(synthetic_header + "\n", encoding="utf-8")
        self.assertEqual(scan_file(path), [(1, "PRIVATE_KEY_BLOCK")])

    def test_binary_file_is_ignored(self) -> None:
        path = self.root / "binary.dat"
        path.write_bytes(b"\x00\x01\x02")
        self.assertEqual(scan_file(path), [])


if __name__ == "__main__":
    unittest.main()
