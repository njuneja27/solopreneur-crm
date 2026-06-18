from __future__ import annotations

from datetime import date
from pathlib import Path
import tempfile
import unittest

from openpyxl import load_workbook

from solopreneur_crm.config import CRMConfig
from solopreneur_crm.reminders import build_candidate_report, build_candidates, build_plan, parse_marker
from solopreneur_crm.workbook import (
    append_completed_interactions,
    create_template,
    refresh_dashboard,
)


class ReminderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.path = Path(self.tmpdir.name) / "crm.xlsx"
        create_template(self.path)
        self.config = CRMConfig(tracker_path=Path(self.tmpdir.name), workbook_filename="crm.xlsx")

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_template_builds_expected_workbook(self) -> None:
        wb = load_workbook(self.path, data_only=False)
        self.assertEqual(
            wb.sheetnames,
            ["Dashboard", "Contacts", "Interactions", "Outreach", "Lists", "Guide"],
        )
        self.assertEqual(wb["Contacts"]["A1"].value, "Contact ID")
        self.assertIn("COUNTIF", wb["Dashboard"]["B4"].value)

    def test_demo_scheduled_contact_is_excluded(self) -> None:
        candidates = build_candidates(str(self.path), self.config, today=date(2026, 6, 18))
        titles = [candidate.title for candidate in candidates]
        self.assertTrue(any("Northstar Robotics" in title for title in titles))
        self.assertFalse(any("Harbor Analytics" in title for title in titles))

    def test_overdue_contact_still_generates_candidate(self) -> None:
        wb = load_workbook(self.path)
        ws = wb["Contacts"]
        ws["L2"] = date(2026, 6, 1)
        wb.save(self.path)

        candidates = build_candidates(str(self.path), self.config, today=date(2026, 6, 18))
        northstar = [item for item in candidates if item.contact_id == "C-001"]
        self.assertEqual(len(northstar), 2)
        self.assertEqual(northstar[0].due_at.date(), date(2026, 6, 1))

    def test_sensitive_text_skips_candidate(self) -> None:
        wb = load_workbook(self.path)
        ws = wb["Contacts"]
        address = "riley" + "@" + "example" + "." + "com"
        ws["M2"] = f"Email {address} with the details"
        wb.save(self.path)

        candidates = build_candidates(str(self.path), self.config, today=date(2026, 6, 18))
        self.assertFalse(any(item.key == "Contacts:C-001" for item in candidates))

    def test_sensitive_text_skip_is_reported_without_sensitive_text(self) -> None:
        wb = load_workbook(self.path)
        ws = wb["Contacts"]
        address = "riley" + "@" + "example" + "." + "com"
        ws["M2"] = f"Email {address} with the details"
        wb.save(self.path)

        report = build_candidate_report(str(self.path), self.config, today=date(2026, 6, 18))

        self.assertIn("privacy-sensitive reminder text: Contacts:C-001", report.skip)
        self.assertFalse(any(address in reason for reason in report.skip))

    def test_plan_handles_existing_replace_and_obsolete(self) -> None:
        candidates = build_candidates(str(self.path), self.config, today=date(2026, 6, 18))
        existing = [
            {"key": "Contacts:C-001", "completed": "false"},
            {"key": "Contacts:C-999", "completed": "false"},
        ]
        plan = build_plan(candidates, existing, replace_existing=True, delete_obsolete=True)
        self.assertTrue(any(item.key == "Contacts:C-001" for item in plan.replace))
        self.assertIn("Contacts:C-999", plan.delete_obsolete)

    def test_completed_reminder_writeback_appends_interaction(self) -> None:
        count = append_completed_interactions(
            self.path,
            [{"contact_id": "C-001", "title": "Follow up with Riley Chen at Northstar Robotics"}],
            recorded_at=date(2026, 6, 18),
        )
        self.assertEqual(count, 1)
        wb = load_workbook(self.path, data_only=True)
        ws = wb["Interactions"]
        self.assertEqual(ws.cell(ws.max_row, 2).value, "C-001")
        self.assertEqual(ws.cell(ws.max_row, 6).value, "Completed")

    def test_dashboard_refresh_preserves_formula_cells(self) -> None:
        refresh_dashboard(self.path, self.config)
        wb = load_workbook(self.path, data_only=False)
        self.assertEqual(wb["Dashboard"]["A1"].value, "Solopreneur CRM Dashboard")
        self.assertIn("COUNTIFS", wb["Dashboard"]["B5"].value)

    def test_marker_parser_requires_expected_marker(self) -> None:
        marker = "[solopreneur-crm:id=C-001:source=Contacts]"
        self.assertEqual(parse_marker(marker, "solopreneur-crm"), ("C-001", "Contacts"))
        self.assertIsNone(parse_marker(marker, "other-tool"))


if __name__ == "__main__":
    unittest.main()
