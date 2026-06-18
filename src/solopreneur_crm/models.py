from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class ContactRow:
    contact_id: str
    company: str
    person: str
    role: str
    email: str
    phone: str
    status: str
    priority: str
    owner: str
    source: str
    last_contact_date: date | None
    next_follow_up_date: date | None
    next_action: str
    notes_file: str
    tags: str


@dataclass(frozen=True)
class OutreachRow:
    outreach_id: str
    contact_id: str
    step: str
    status: str
    due_date: date | None
    message_theme: str
    reminder_eligible: bool
    owner: str


@dataclass(frozen=True)
class ReminderCandidate:
    key: str
    source_sheet: str
    source_id: str
    contact_id: str
    title: str
    notes: str
    due_at: datetime


@dataclass(frozen=True)
class ReminderCandidateReport:
    candidates: tuple[ReminderCandidate, ...]
    skip: tuple[str, ...]


@dataclass(frozen=True)
class ReminderPlan:
    create: tuple[ReminderCandidate, ...]
    replace: tuple[ReminderCandidate, ...]
    delete_obsolete: tuple[str, ...]
    skip: tuple[str, ...]

    @property
    def has_changes(self) -> bool:
        return bool(self.create or self.replace or self.delete_obsolete)
