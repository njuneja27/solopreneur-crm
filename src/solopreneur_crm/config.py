from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path


@dataclass(frozen=True)
class CRMConfig:
    tracker_path: Path = Path(".")
    workbook_filename: str = "examples/solopreneur_crm_template.xlsx"
    reminders_list_name: str = "Solopreneur CRM"
    default_reminder_time: str = "09:00"
    product_display_name: str = "Solopreneur CRM"
    generated_marker: str = "solopreneur-crm"
    active_statuses: tuple[str, ...] = (
        "Active",
        "Warm",
        "Follow-up",
        "Intro Made",
        "Proposal",
    )
    excluded_statuses: tuple[str, ...] = (
        "Closed Won",
        "Closed Lost",
        "Dormant",
        "Do Not Contact",
        "Demo Scheduled",
    )
    sensitive_text_patterns: tuple[str, ...] = (
        r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
        r"https?://\S+",
        r"\b(?:\+?1[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?){2}\d{4}\b",
        r"(?i)\b(api[_-]?key|secret|token|password|credential)\b",  # privacy-scan: allow
    )

    @property
    def workbook_path(self) -> Path:
        return (self.tracker_path / self.workbook_filename).resolve()

    @classmethod
    def from_file(cls, path: str | Path) -> "CRMConfig":
        config_path = Path(path)
        data = json.loads(config_path.read_text(encoding="utf-8"))
        base = config_path.parent
        tracker_path = Path(data.get("tracker_path", "."))
        if not tracker_path.is_absolute():
            tracker_path = (base / tracker_path).resolve()
        return cls(
            tracker_path=tracker_path,
            workbook_filename=data.get("workbook_filename", cls.workbook_filename),
            reminders_list_name=data.get("reminders_list_name", cls.reminders_list_name),
            default_reminder_time=data.get("default_reminder_time", cls.default_reminder_time),
            product_display_name=data.get("product_display_name", cls.product_display_name),
            generated_marker=data.get("generated_marker", cls.generated_marker),
            active_statuses=tuple(data.get("active_statuses", cls.active_statuses)),
            excluded_statuses=tuple(data.get("excluded_statuses", cls.excluded_statuses)),
            sensitive_text_patterns=tuple(
                data.get("sensitive_text_patterns", cls.sensitive_text_patterns)
            ),
        )

    def as_json_dict(self) -> dict[str, object]:
        return {
            "tracker_path": str(self.tracker_path),
            "workbook_filename": self.workbook_filename,
            "reminders_list_name": self.reminders_list_name,
            "default_reminder_time": self.default_reminder_time,
            "product_display_name": self.product_display_name,
            "generated_marker": self.generated_marker,
            "active_statuses": list(self.active_statuses),
            "excluded_statuses": list(self.excluded_statuses),
            "sensitive_text_patterns": list(self.sensitive_text_patterns),
        }
