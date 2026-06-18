from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from openpyxl import load_workbook

from solopreneur_crm.config import CRMConfig
from solopreneur_crm.workbook import create_template, validate_workbook


class WorkbookValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.path = Path(self.tmpdir.name) / "crm.xlsx"
        create_template(self.path)
        self.config = CRMConfig(tracker_path=Path(self.tmpdir.name), workbook_filename="crm.xlsx")

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_template_validates_cleanly(self) -> None:
        self.assertEqual(validate_workbook(self.path, self.config), [])

    def test_missing_required_sheet_and_column_are_reported(self) -> None:
        wb = load_workbook(self.path)
        wb.remove(wb["Guide"])
        wb["Contacts"].delete_cols(13)
        wb.save(self.path)

        findings = validate_workbook(self.path, self.config)

        self.assertIn("Missing sheet: Guide", findings)
        self.assertIn("Contacts missing required column: Next Action", findings)

    def test_duplicate_ids_unknown_statuses_bad_dates_and_broken_links_are_reported(self) -> None:
        wb = load_workbook(self.path)
        contacts = wb["Contacts"]
        contacts["A3"] = "C-001"
        contacts["G2"] = "Mystery"
        contacts["L2"] = "soon"

        outreach = wb["Outreach"]
        outreach["B2"] = "C-999"
        outreach["E2"] = "later"
        wb.save(self.path)

        findings = validate_workbook(self.path, self.config)

        self.assertIn("Contacts row 3 duplicates Contact ID from row 2: C-001", findings)
        self.assertIn("Contacts row 2 has unknown status: Mystery", findings)
        self.assertIn("Contacts row 2 has invalid Next Follow Up Date: soon", findings)
        self.assertIn("Outreach row 2 references unknown Contact ID: C-999", findings)
        self.assertIn("Outreach row 2 has invalid Due Date: later", findings)


if __name__ == "__main__":
    unittest.main()
