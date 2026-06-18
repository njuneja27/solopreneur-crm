from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from .config import CRMConfig
from .models import ContactRow, OutreachRow


CONTACT_HEADERS = [
    "Contact ID",
    "Company",
    "Person",
    "Role",
    "Email",
    "Phone",
    "Status",
    "Priority",
    "Owner",
    "Source",
    "Last Contact Date",
    "Next Follow Up Date",
    "Next Action",
    "Notes File",
    "Tags",
]

INTERACTION_HEADERS = [
    "Interaction ID",
    "Contact ID",
    "Date",
    "Channel",
    "Summary",
    "Outcome",
    "Next Action",
    "Next Follow Up Date",
    "Reminder Eligible",
    "Sensitive OK",
]

OUTREACH_HEADERS = [
    "Outreach ID",
    "Contact ID",
    "Step",
    "Status",
    "Due Date",
    "Message Theme",
    "Reminder Eligible",
    "Owner",
]

REQUIRED_SHEETS = ["Dashboard", "Contacts", "Interactions", "Outreach", "Lists", "Guide"]

CONTACT_REQUIRED_HEADERS = [
    "Contact ID",
    "Company",
    "Person",
    "Status",
    "Priority",
    "Last Contact Date",
    "Next Follow Up Date",
    "Next Action",
]

INTERACTION_REQUIRED_HEADERS = [
    "Interaction ID",
    "Contact ID",
    "Date",
    "Summary",
    "Outcome",
]

OUTREACH_REQUIRED_HEADERS = [
    "Outreach ID",
    "Contact ID",
    "Step",
    "Status",
    "Due Date",
    "Reminder Eligible",
]


def create_template(output_path: str | Path) -> Path:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    default = wb.active
    wb.remove(default)

    dashboard = wb.create_sheet("Dashboard")
    contacts = wb.create_sheet("Contacts")
    interactions = wb.create_sheet("Interactions")
    outreach = wb.create_sheet("Outreach")
    lists = wb.create_sheet("Lists")
    guide = wb.create_sheet("Guide")

    _build_contacts(contacts)
    _build_interactions(interactions)
    _build_outreach(outreach)
    _build_lists(lists)
    _build_dashboard(dashboard)
    _build_guide(guide)

    wb.save(output)
    return output


def load_contacts(path: str | Path) -> list[ContactRow]:
    ws = load_workbook(path, data_only=True)["Contacts"]
    rows = _rows_as_dicts(ws)
    return [
        ContactRow(
            contact_id=str(row.get("Contact ID") or "").strip(),
            company=str(row.get("Company") or "").strip(),
            person=str(row.get("Person") or "").strip(),
            role=str(row.get("Role") or "").strip(),
            email=str(row.get("Email") or "").strip(),
            phone=str(row.get("Phone") or "").strip(),
            status=str(row.get("Status") or "").strip(),
            priority=str(row.get("Priority") or "").strip(),
            owner=str(row.get("Owner") or "").strip(),
            source=str(row.get("Source") or "").strip(),
            last_contact_date=_coerce_date(row.get("Last Contact Date")),
            next_follow_up_date=_coerce_date(row.get("Next Follow Up Date")),
            next_action=str(row.get("Next Action") or "").strip(),
            notes_file=str(row.get("Notes File") or "").strip(),
            tags=str(row.get("Tags") or "").strip(),
        )
        for row in rows
        if str(row.get("Contact ID") or "").strip()
    ]


def load_outreach(path: str | Path) -> list[OutreachRow]:
    ws = load_workbook(path, data_only=True)["Outreach"]
    rows = _rows_as_dicts(ws)
    return [
        OutreachRow(
            outreach_id=str(row.get("Outreach ID") or "").strip(),
            contact_id=str(row.get("Contact ID") or "").strip(),
            step=str(row.get("Step") or "").strip(),
            status=str(row.get("Status") or "").strip(),
            due_date=_coerce_date(row.get("Due Date")),
            message_theme=str(row.get("Message Theme") or "").strip(),
            reminder_eligible=_is_yes(row.get("Reminder Eligible")),
            owner=str(row.get("Owner") or "").strip(),
        )
        for row in rows
        if str(row.get("Outreach ID") or "").strip()
    ]


def append_completed_interactions(
    path: str | Path,
    completions: list[dict[str, str]],
    recorded_at: date | None = None,
) -> int:
    if not completions:
        return 0
    workbook_path = Path(path)
    wb = load_workbook(workbook_path)
    ws = wb["Interactions"]
    next_row = ws.max_row + 1
    today = recorded_at or date.today()

    for index, completion in enumerate(completions, start=1):
        interaction_id = f"RI-{today:%Y%m%d}-{next_row + index - 1:03d}"
        ws.append(
            [
                interaction_id,
                completion.get("contact_id", ""),
                today,
                "Reminder",
                completion.get("title", "Completed generated reminder"),
                "Completed",
                "",
                "",
                "No",
                "Yes",
            ]
        )
    _format_date_columns(ws, [3, 8])
    wb.save(workbook_path)
    return len(completions)


def refresh_dashboard(path: str | Path, config: CRMConfig | None = None) -> None:
    workbook_path = Path(path)
    wb = load_workbook(workbook_path)
    if "Dashboard" not in wb.sheetnames:
        wb.create_sheet("Dashboard", 0)
    ws = wb["Dashboard"]
    _build_dashboard(ws, clear=True)
    wb.save(workbook_path)


def validate_workbook(path: str | Path, config: CRMConfig) -> list[str]:
    wb = load_workbook(path, data_only=True)
    findings: list[str] = []

    for sheet_name in REQUIRED_SHEETS:
        if sheet_name not in wb.sheetnames:
            findings.append(f"Missing sheet: {sheet_name}")

    if "Contacts" in wb.sheetnames:
        findings.extend(
            _validate_sheet_headers(wb["Contacts"], "Contacts", CONTACT_REQUIRED_HEADERS)
        )
    if "Interactions" in wb.sheetnames:
        findings.extend(
            _validate_sheet_headers(
                wb["Interactions"],
                "Interactions",
                INTERACTION_REQUIRED_HEADERS,
            )
        )
    if "Outreach" in wb.sheetnames:
        findings.extend(
            _validate_sheet_headers(wb["Outreach"], "Outreach", OUTREACH_REQUIRED_HEADERS)
        )

    valid_statuses = set(config.active_statuses) | set(config.excluded_statuses)
    contact_ids: set[str] = set()

    if "Contacts" in wb.sheetnames:
        contacts = wb["Contacts"]
        headers = _header_map(contacts)
        contact_ids = _collect_unique_ids(
            contacts,
            headers,
            sheet_name="Contacts",
            id_header="Contact ID",
            findings=findings,
        )
        _validate_statuses(
            contacts,
            headers,
            sheet_name="Contacts",
            valid_statuses=valid_statuses,
            findings=findings,
        )
        _validate_date_columns(
            contacts,
            headers,
            sheet_name="Contacts",
            date_headers=["Last Contact Date", "Next Follow Up Date"],
            findings=findings,
        )

    if "Interactions" in wb.sheetnames:
        interactions = wb["Interactions"]
        headers = _header_map(interactions)
        _collect_unique_ids(
            interactions,
            headers,
            sheet_name="Interactions",
            id_header="Interaction ID",
            findings=findings,
        )
        _validate_contact_references(
            interactions,
            headers,
            sheet_name="Interactions",
            contact_ids=contact_ids,
            findings=findings,
        )
        _validate_date_columns(
            interactions,
            headers,
            sheet_name="Interactions",
            date_headers=["Date", "Next Follow Up Date"],
            findings=findings,
        )

    if "Outreach" in wb.sheetnames:
        outreach = wb["Outreach"]
        headers = _header_map(outreach)
        _collect_unique_ids(
            outreach,
            headers,
            sheet_name="Outreach",
            id_header="Outreach ID",
            findings=findings,
        )
        _validate_contact_references(
            outreach,
            headers,
            sheet_name="Outreach",
            contact_ids=contact_ids,
            findings=findings,
        )
        _validate_statuses(
            outreach,
            headers,
            sheet_name="Outreach",
            valid_statuses=valid_statuses,
            findings=findings,
        )
        _validate_date_columns(
            outreach,
            headers,
            sheet_name="Outreach",
            date_headers=["Due Date"],
            findings=findings,
        )

    return findings


def _rows_as_dicts(ws: Any) -> list[dict[str, Any]]:
    header = [cell.value for cell in ws[1]]
    result: list[dict[str, Any]] = []
    for values in ws.iter_rows(min_row=2, values_only=True):
        if not any(value is not None and str(value).strip() for value in values):
            continue
        result.append({str(key): value for key, value in zip(header, values) if key})
    return result


def _header_map(ws: Any) -> dict[str, int]:
    return {
        str(cell.value).strip(): cell.column
        for cell in ws[1]
        if cell.value is not None and str(cell.value).strip()
    }


def _validate_sheet_headers(ws: Any, sheet_name: str, required: list[str]) -> list[str]:
    headers = _header_map(ws)
    return [f"{sheet_name} missing required column: {header}" for header in required if header not in headers]


def _collect_unique_ids(
    ws: Any,
    headers: dict[str, int],
    sheet_name: str,
    id_header: str,
    findings: list[str],
) -> set[str]:
    column = headers.get(id_header)
    if not column:
        return set()

    seen: dict[str, int] = {}
    ids: set[str] = set()
    for row_number in range(2, ws.max_row + 1):
        value = _cell_text(ws, row_number, column)
        if not value:
            continue
        ids.add(value)
        if value in seen:
            findings.append(
                f"{sheet_name} row {row_number} duplicates {id_header} from row {seen[value]}: {value}"
            )
        else:
            seen[value] = row_number
    return ids


def _validate_statuses(
    ws: Any,
    headers: dict[str, int],
    sheet_name: str,
    valid_statuses: set[str],
    findings: list[str],
) -> None:
    column = headers.get("Status")
    if not column:
        return
    for row_number in range(2, ws.max_row + 1):
        value = _cell_text(ws, row_number, column)
        if value and value not in valid_statuses:
            findings.append(f"{sheet_name} row {row_number} has unknown status: {value}")


def _validate_contact_references(
    ws: Any,
    headers: dict[str, int],
    sheet_name: str,
    contact_ids: set[str],
    findings: list[str],
) -> None:
    column = headers.get("Contact ID")
    if not column or not contact_ids:
        return
    for row_number in range(2, ws.max_row + 1):
        value = _cell_text(ws, row_number, column)
        if value and value not in contact_ids:
            findings.append(f"{sheet_name} row {row_number} references unknown Contact ID: {value}")


def _validate_date_columns(
    ws: Any,
    headers: dict[str, int],
    sheet_name: str,
    date_headers: list[str],
    findings: list[str],
) -> None:
    for header in date_headers:
        column = headers.get(header)
        if not column:
            continue
        for row_number in range(2, ws.max_row + 1):
            value = ws.cell(row=row_number, column=column).value
            if value not in (None, "") and _coerce_date(value) is None:
                findings.append(f"{sheet_name} row {row_number} has invalid {header}: {value}")


def _cell_text(ws: Any, row_number: int, column: int) -> str:
    return str(ws.cell(row=row_number, column=column).value or "").strip()


def _coerce_date(value: Any) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str) and value.strip():
        try:
            return datetime.fromisoformat(value.strip()).date()
        except ValueError:
            return None
    return None


def _is_yes(value: Any) -> bool:
    return str(value or "").strip().lower() in {"yes", "y", "true", "1"}


def _build_contacts(ws: Any) -> None:
    _write_table(
        ws,
        CONTACT_HEADERS,
        [
            [
                "C-001",
                "Northstar Robotics",
                "Riley Chen",
                "Founder",
                "",
                "",
                "Active",
                "High",
                "Owner",
                "Referral",
                date(2026, 6, 9),
                date(2026, 6, 22),
                "Send short recap and ask about pilot timing",
                "notes/northstar-robotics.md",
                "robotics; pilot",
            ],
            [
                "C-002",
                "Harbor Analytics",
                "Maya Patel",
                "COO",
                "",
                "",
                "Demo Scheduled",
                "Medium",
                "Owner",
                "Inbound",
                date(2026, 6, 11),
                date(2026, 6, 19),
                "Prepare for scheduled demo",
                "notes/harbor-analytics.md",
                "analytics; demo",
            ],
            [
                "C-003",
                "Brightline Studio",
                "Jordan Lee",
                "Principal",
                "",
                "",
                "Warm",
                "Low",
                "Owner",
                "Conference",
                date(2026, 6, 1),
                date(2026, 6, 24),
                "Share one-page implementation outline",
                "notes/brightline-studio.md",
                "services; design partner",
            ],
        ],
    )
    _add_validation(ws, "G2:G200", '"Active,Warm,Follow-up,Intro Made,Proposal,Demo Scheduled,Closed Won,Closed Lost,Dormant,Do Not Contact"')
    _add_validation(ws, "H2:H200", '"High,Medium,Low"')
    _format_date_columns(ws, [11, 12])
    _size_columns(
        ws,
        {
            1: 12,
            2: 24,
            3: 20,
            4: 18,
            5: 24,
            6: 16,
            7: 18,
            8: 12,
            9: 14,
            10: 16,
            11: 16,
            12: 18,
            13: 38,
            14: 28,
            15: 22,
        },
    )


def _build_interactions(ws: Any) -> None:
    _write_table(
        ws,
        INTERACTION_HEADERS,
        [
            [
                "I-001",
                "C-001",
                date(2026, 6, 9),
                "Call",
                "Discussed discovery goals and success criteria",
                "Follow-up needed",
                "Send recap",
                date(2026, 6, 22),
                "Yes",
                "Yes",
            ],
            [
                "I-002",
                "C-003",
                date(2026, 6, 1),
                "Email",
                "Shared introductory note",
                "Interested",
                "Send outline",
                date(2026, 6, 24),
                "Yes",
                "Yes",
            ],
        ],
    )
    _add_validation(ws, "I2:I200", '"Yes,No"')
    _add_validation(ws, "J2:J200", '"Yes,No"')
    _format_date_columns(ws, [3, 8])
    _size_columns(ws, {1: 14, 2: 12, 3: 14, 4: 14, 5: 42, 6: 20, 7: 28, 8: 18, 9: 18, 10: 14})


def _build_outreach(ws: Any) -> None:
    _write_table(
        ws,
        OUTREACH_HEADERS,
        [
            [
                "O-001",
                "C-001",
                "Recap",
                "Active",
                date(2026, 6, 22),
                "Concise recap and timing question",
                "Yes",
                "Owner",
            ],
            [
                "O-002",
                "C-002",
                "Demo prep",
                "Demo Scheduled",
                date(2026, 6, 19),
                "Calendar meeting prep only",
                "No",
                "Owner",
            ],
        ],
    )
    _add_validation(ws, "D2:D200", '"Active,Warm,Follow-up,Intro Made,Proposal,Demo Scheduled,Closed Won,Closed Lost,Dormant,Do Not Contact"')
    _add_validation(ws, "G2:G200", '"Yes,No"')
    _format_date_columns(ws, [5])
    _size_columns(ws, {1: 14, 2: 12, 3: 18, 4: 18, 5: 14, 6: 36, 7: 18, 8: 14})


def _build_lists(ws: Any) -> None:
    ws.append(["Statuses", "Type", "Reminder Rule"])
    rows = [
        ("Active", "Active", "Eligible with next follow-up date"),
        ("Warm", "Active", "Eligible with next follow-up date"),
        ("Follow-up", "Active", "Eligible with next follow-up date"),
        ("Intro Made", "Active", "Eligible with next follow-up date"),
        ("Proposal", "Active", "Eligible with next follow-up date"),
        ("Demo Scheduled", "Excluded", "Calendar should own scheduled meetings"),
        ("Closed Won", "Excluded", "No routine prospect follow-up"),
        ("Closed Lost", "Excluded", "No routine prospect follow-up"),
        ("Dormant", "Excluded", "No routine prospect follow-up"),
        ("Do Not Contact", "Excluded", "Never generate reminders"),
    ]
    for row in rows:
        ws.append(row)
    _style_table(ws, len(rows) + 1, 3)
    _size_columns(ws, {1: 22, 2: 14, 3: 42})


def _build_dashboard(ws: Any, clear: bool = False) -> None:
    if clear:
        ws.delete_rows(1, ws.max_row)
    ws.sheet_view.showGridLines = False
    ws["A1"] = "Solopreneur CRM Dashboard"
    ws["A1"].font = Font(size=16, bold=True, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor="1F4E5F")
    ws.merge_cells("A1:H1")
    ws["A3"] = "Pipeline"
    ws["A4"] = "Active contacts"
    ws["B4"] = '=COUNTIF(Contacts!G:G,"Active")+COUNTIF(Contacts!G:G,"Warm")+COUNTIF(Contacts!G:G,"Follow-up")+COUNTIF(Contacts!G:G,"Intro Made")+COUNTIF(Contacts!G:G,"Proposal")'
    ws["A5"] = "Upcoming follow-ups"
    ws["B5"] = '=COUNTIFS(Contacts!L:L,">="&TODAY(),Contacts!L:L,"<="&TODAY()+14)'
    ws["A6"] = "Overdue follow-ups"
    ws["B6"] = '=COUNTIFS(Contacts!L:L,"<"&TODAY(),Contacts!L:L,"<>")'
    ws["D3"] = "Operating Notes"
    ws["D4"] = "Workbook is canonical. Reminders are derived. Keep sensitive detail out of reminder text."
    ws["D4"].alignment = Alignment(wrap_text=True, vertical="top")
    for cell in ["A3", "D3"]:
        ws[cell].font = Font(bold=True, color="FFFFFF")
        ws[cell].fill = PatternFill("solid", fgColor="497A7A")
    for row in range(4, 7):
        ws[f"A{row}"].font = Font(bold=True)
        ws[f"B{row}"].fill = PatternFill("solid", fgColor="E9F3F1")
    _size_columns(ws, {1: 24, 2: 16, 3: 4, 4: 24, 5: 24, 6: 14, 7: 14, 8: 14})
    ws.row_dimensions[1].height = 24
    ws.row_dimensions[4].height = 42
    thin = Side(style="thin", color="C9D8D5")
    for row in ws.iter_rows(min_row=3, max_row=6, min_col=1, max_col=5):
        for cell in row:
            cell.border = Border(top=thin, bottom=thin, left=thin, right=thin)


def _build_guide(ws: Any) -> None:
    ws.sheet_view.showGridLines = False
    rows = [
        ("Solopreneur CRM Guide", ""),
        ("1", "Use Contacts as the canonical pipeline table."),
        ("2", "Use Interactions for dated touchpoints and completed reminder writeback."),
        ("3", "Use Outreach for planned steps that may become generated reminders."),
        ("4", "Keep real notes local and uncommitted."),
        ("5", "Run reminder sync in dry-run mode before apply mode."),
    ]
    for row in rows:
        ws.append(row)
    ws["A1"].font = Font(size=16, bold=True, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor="1F4E5F")
    ws.merge_cells("A1:B1")
    for row in range(2, len(rows) + 1):
        ws[f"A{row}"].font = Font(bold=True)
        ws[f"B{row}"].alignment = Alignment(wrap_text=True)
    _size_columns(ws, {1: 8, 2: 80})


def _write_table(ws: Any, headers: list[str], rows: list[list[Any]]) -> None:
    ws.append(headers)
    for row in rows:
        ws.append(row)
    _style_table(ws, len(rows) + 1, len(headers))
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(rows) + 1}"


def _style_table(ws: Any, max_row: int, max_col: int) -> None:
    ws.sheet_view.showGridLines = False
    header_fill = PatternFill("solid", fgColor="1F4E5F")
    body_fill = PatternFill("solid", fgColor="F8FBFA")
    alt_fill = PatternFill("solid", fgColor="EEF6F4")
    thin = Side(style="thin", color="D4E2DF")
    for row in ws.iter_rows(min_row=1, max_row=max_row, min_col=1, max_col=max_col):
        for cell in row:
            cell.border = Border(top=thin, bottom=thin, left=thin, right=thin)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            if cell.row == 1:
                cell.fill = header_fill
                cell.font = Font(bold=True, color="FFFFFF")
            else:
                cell.fill = alt_fill if cell.row % 2 == 0 else body_fill
    for row_idx in range(1, max_row + 1):
        ws.row_dimensions[row_idx].height = 22 if row_idx > 1 else 24


def _add_validation(ws: Any, range_ref: str, formula: str) -> None:
    validation = DataValidation(type="list", formula1=formula, allow_blank=True)
    ws.add_data_validation(validation)
    validation.add(range_ref)


def _format_date_columns(ws: Any, columns: list[int]) -> None:
    for col_idx in columns:
        for cell in ws.iter_cols(min_col=col_idx, max_col=col_idx, min_row=2):
            for item in cell:
                item.number_format = "yyyy-mm-dd"


def _size_columns(ws: Any, widths: dict[int, int]) -> None:
    for col_idx, width in widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width
