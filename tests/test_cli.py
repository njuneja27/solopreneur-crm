from __future__ import annotations

from contextlib import ExitStack, redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from solopreneur_crm.cli import main
from solopreneur_crm.config import CRMConfig


class CLITests(unittest.TestCase):
    def test_record_completed_dry_run_output_names_workbook_writeback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workbook_path = Path(tmp) / "crm.xlsx"
            config = CRMConfig(tracker_path=Path(tmp), workbook_filename="crm.xlsx")
            stdout = StringIO()

            with ExitStack() as stack:
                stack.enter_context(
                    patch("solopreneur_crm.cli.CRMConfig.from_file", return_value=config)
                )
                stack.enter_context(patch("solopreneur_crm.cli.build_candidates", return_value=()))
                stack.enter_context(
                    patch("solopreneur_crm.cli.load_existing_generated_reminders", return_value=[])
                )
                stack.enter_context(
                    patch(
                        "solopreneur_crm.cli.completed_generated_reminders",
                        return_value=[{"contact_id": "C-001", "title": "Follow up"}],
                    )
                )
                stack.enter_context(
                    patch("solopreneur_crm.cli.append_completed_interactions", return_value=1)
                )
                stack.enter_context(redirect_stdout(stdout))
                result = main(
                    [
                        "reminders",
                        "--config",
                        "config.example.json",
                        "--workbook",
                        str(workbook_path),
                        "--record-completed",
                    ]
                )

        self.assertEqual(result, 0)
        output = stdout.getvalue()
        self.assertIn("Workbook writeback applied: recorded completed reminders: 1", output)
        self.assertIn("Apple Reminders dry run only. Workbook writeback was applied", output)


if __name__ == "__main__":
    unittest.main()
