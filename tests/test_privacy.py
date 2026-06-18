from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from solopreneur_crm.config import CRMConfig
from solopreneur_crm.privacy import compile_patterns, scan_path


class PrivacyTests(unittest.TestCase):
    def test_scan_finds_common_sensitive_values(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "draft.md"
            address = "person" + "@" + "example" + "." + "com"
            path.write_text(f"Contact me at {address}\n", encoding="utf-8")

            findings = scan_path(path, compile_patterns(CRMConfig().sensitive_text_patterns))
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0].line_number, 1)

    def test_scan_ignores_workbooks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "private.xlsx"
            address = "person" + "@" + "example" + "." + "com"
            path.write_text(f"{address}\n", encoding="utf-8")

            findings = scan_path(Path(tmp), compile_patterns(CRMConfig().sensitive_text_patterns))
            self.assertEqual(findings, [])


if __name__ == "__main__":
    unittest.main()
