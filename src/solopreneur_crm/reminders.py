from __future__ import annotations

from datetime import date, datetime, time
import platform
import re
import subprocess

from .config import CRMConfig
from .models import ContactRow, OutreachRow, ReminderCandidate, ReminderPlan
from .privacy import compile_patterns, has_sensitive_text
from .workbook import load_contacts, load_outreach


MARKER_RE = re.compile(
    r"\[(?P<marker>[\w.-]+):id=(?P<id>[^:\]]+):source=(?P<source>[^:\]]+)\]"
)


def build_candidates(
    workbook_path: str,
    config: CRMConfig,
    today: date | None = None,
) -> tuple[ReminderCandidate, ...]:
    current_day = today or date.today()
    default_time = _parse_time(config.default_reminder_time)
    patterns = compile_patterns(config.sensitive_text_patterns)
    contacts = {contact.contact_id: contact for contact in load_contacts(workbook_path)}
    candidates: list[ReminderCandidate] = []

    for contact in contacts.values():
        if not _is_contact_eligible(contact, config):
            continue
        due_date = contact.next_follow_up_date
        if due_date is None:
            continue
        candidate = _candidate_from_contact(contact, due_date, default_time, config)
        if has_sensitive_text(f"{candidate.title}\n{candidate.notes}", patterns):
            continue
        candidates.append(candidate)

    for outreach in load_outreach(workbook_path):
        contact = contacts.get(outreach.contact_id)
        if not contact or not _is_outreach_eligible(outreach, config):
            continue
        candidate = _candidate_from_outreach(outreach, contact, outreach.due_date, default_time, config)
        if has_sensitive_text(f"{candidate.title}\n{candidate.notes}", patterns):
            continue
        candidates.append(candidate)

    return tuple(sorted(candidates, key=lambda item: (item.due_at, item.key)))


def build_plan(
    candidates: tuple[ReminderCandidate, ...],
    existing: list[dict[str, str]] | None = None,
    replace_existing: bool = False,
    delete_obsolete: bool = False,
) -> ReminderPlan:
    existing_by_key = {
        item["key"]: item
        for item in existing or []
        if item.get("key") and not _is_truthy(item.get("completed", ""))
    }
    candidate_by_key = {candidate.key: candidate for candidate in candidates}

    create: list[ReminderCandidate] = []
    replace: list[ReminderCandidate] = []
    skip: list[str] = []

    for candidate in candidates:
        if candidate.key not in existing_by_key:
            create.append(candidate)
        elif replace_existing:
            replace.append(candidate)
        else:
            skip.append(f"already exists: {candidate.key}")

    obsolete = tuple(
        sorted(key for key in existing_by_key if key not in candidate_by_key)
        if delete_obsolete
        else ()
    )

    return ReminderPlan(
        create=tuple(create),
        replace=tuple(replace),
        delete_obsolete=obsolete,
        skip=tuple(skip),
    )


def duplicate_followup_warnings(candidates: tuple[ReminderCandidate, ...]) -> tuple[str, ...]:
    grouped: dict[tuple[str, date], list[ReminderCandidate]] = {}
    for candidate in candidates:
        grouped.setdefault((candidate.contact_id, candidate.due_at.date()), []).append(candidate)

    warnings: list[str] = []
    for (contact_id, due_date), items in sorted(grouped.items()):
        if len(items) < 2:
            continue
        keys = ", ".join(item.key for item in sorted(items, key=lambda item: item.key))
        warnings.append(f"multiple reminders for {contact_id} on {due_date:%Y-%m-%d}: {keys}")
    return tuple(warnings)


def parse_marker(text: str, expected_marker: str) -> tuple[str, str] | None:
    match = MARKER_RE.search(text or "")
    if not match or match.group("marker") != expected_marker:
        return None
    return match.group("id"), match.group("source")


def marker_for(candidate: ReminderCandidate, config: CRMConfig) -> str:
    return f"[{config.generated_marker}:id={candidate.source_id}:source={candidate.source_sheet}]"


def apply_plan(plan: ReminderPlan, config: CRMConfig) -> None:
    if platform.system() != "Darwin":
        raise RuntimeError("Apple Reminders apply mode requires macOS.")

    for key in plan.delete_obsolete:
        source_id = key.split(":", maxsplit=1)[1] if ":" in key else key
        _run_osascript(_delete_script(config.reminders_list_name, config.generated_marker, source_id))

    for candidate in (*plan.replace, *plan.create):
        if candidate in plan.replace:
            _run_osascript(
                _delete_script(config.reminders_list_name, config.generated_marker, candidate.source_id)
            )
        _run_osascript(_create_script(config.reminders_list_name, candidate, config))


def load_existing_generated_reminders(
    config: CRMConfig,
    allow_unavailable: bool = False,
) -> list[dict[str, str]]:
    if platform.system() != "Darwin":
        return []
    try:
        output = _run_osascript(_list_script(config.reminders_list_name, config.generated_marker))
    except (FileNotFoundError, subprocess.CalledProcessError):
        if allow_unavailable:
            return []
        raise
    reminders: list[dict[str, str]] = []
    for line in output.splitlines():
        parts = line.split("\t")
        if len(parts) < 4:
            continue
        title, body, completed, reminder_id = parts[:4]
        parsed = parse_marker(body, config.generated_marker)
        if not parsed:
            continue
        source_id, source = parsed
        reminders.append(
            {
                "key": f"{source}:{source_id}",
                "source_id": source_id,
                "source": source,
                "title": title,
                "body": body,
                "completed": completed,
                "reminder_id": reminder_id,
            }
        )
    return reminders


def completed_generated_reminders(config: CRMConfig) -> list[dict[str, str]]:
    existing = load_existing_generated_reminders(config)
    completions: list[dict[str, str]] = []
    for item in existing:
        if not _is_truthy(item.get("completed", "")):
            continue
        completions.append(
            {
                "contact_id": item.get("source_id", ""),
                "title": item.get("title", "Completed generated reminder"),
            }
        )
    return completions


def _is_contact_eligible(contact: ContactRow, config: CRMConfig) -> bool:
    if not contact.contact_id:
        return False
    if contact.status in config.excluded_statuses:
        return False
    if contact.status not in config.active_statuses:
        return False
    return bool(contact.next_follow_up_date and contact.next_action)


def _is_outreach_eligible(outreach: OutreachRow, config: CRMConfig) -> bool:
    if not outreach.reminder_eligible:
        return False
    if outreach.status in config.excluded_statuses:
        return False
    if outreach.status not in config.active_statuses:
        return False
    return bool(outreach.due_date)


def _candidate_from_contact(
    contact: ContactRow,
    due_date: date,
    default_time: time,
    config: CRMConfig,
) -> ReminderCandidate:
    due_at = datetime.combine(due_date, default_time)
    source_id = contact.contact_id
    title = f"Follow up with {contact.person} at {contact.company}"
    notes = "\n".join(
        [
            contact.next_action,
            marker_for(
                ReminderCandidate(
                    key=f"Contacts:{source_id}",
                    source_sheet="Contacts",
                    source_id=source_id,
                    contact_id=contact.contact_id,
                    title=title,
                    notes="",
                    due_at=due_at,
                ),
                config,
            ),
        ]
    )
    return ReminderCandidate(
        key=f"Contacts:{source_id}",
        source_sheet="Contacts",
        source_id=source_id,
        contact_id=contact.contact_id,
        title=title,
        notes=notes,
        due_at=due_at,
    )


def _candidate_from_outreach(
    outreach: OutreachRow,
    contact: ContactRow,
    due_date: date | None,
    default_time: time,
    config: CRMConfig,
) -> ReminderCandidate:
    assert due_date is not None
    due_at = datetime.combine(due_date, default_time)
    title = f"{outreach.step}: {contact.person} at {contact.company}"
    source_id = outreach.outreach_id
    placeholder = ReminderCandidate(
        key=f"Outreach:{source_id}",
        source_sheet="Outreach",
        source_id=source_id,
        contact_id=contact.contact_id,
        title=title,
        notes="",
        due_at=due_at,
    )
    notes = "\n".join([outreach.message_theme, marker_for(placeholder, config)])
    return ReminderCandidate(
        key=f"Outreach:{source_id}",
        source_sheet="Outreach",
        source_id=source_id,
        contact_id=contact.contact_id,
        title=title,
        notes=notes,
        due_at=due_at,
    )


def _parse_time(value: str) -> time:
    hour, minute = value.split(":", maxsplit=1)
    return time(hour=int(hour), minute=int(minute))


def _is_truthy(value: str) -> bool:
    return str(value).strip().lower() in {"true", "yes", "1", "completed"}


def _run_osascript(script: str) -> str:
    result = subprocess.run(
        ["osascript", "-e", script],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def _apple_string(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _create_script(list_name: str, candidate: ReminderCandidate, config: CRMConfig) -> str:
    title = _apple_string(candidate.title)
    body = _apple_string(candidate.notes)
    list_name = _apple_string(list_name)
    due = candidate.due_at.strftime("%B %d, %Y %I:%M:%S %p")
    return f'''
tell application "Reminders"
  if not (exists list "{list_name}") then make new list with properties {{name:"{list_name}"}}
  set targetList to list "{list_name}"
  make new reminder at end of reminders of targetList with properties {{name:"{title}", body:"{body}", due date:date "{due}"}}
end tell
'''


def _delete_script(list_name: str, marker: str, source_id: str) -> str:
    list_name = _apple_string(list_name)
    marker_text = _apple_string(f"[{marker}:id={source_id}:")
    return f'''
tell application "Reminders"
  if exists list "{list_name}" then
    repeat with itemRef in reminders of list "{list_name}"
      set bodyText to body of itemRef as text
      if bodyText contains "{marker_text}" then delete itemRef
    end repeat
  end if
end tell
'''


def _list_script(list_name: str, marker: str) -> str:
    list_name = _apple_string(list_name)
    marker_text = _apple_string(f"[{marker}:")
    return f'''
set outputLines to {{}}
tell application "Reminders"
  if exists list "{list_name}" then
    repeat with itemRef in reminders of list "{list_name}"
      set bodyText to body of itemRef as text
      if bodyText contains "{marker_text}" then
        set end of outputLines to (name of itemRef as text) & tab & bodyText & tab & (completed of itemRef as text) & tab & (id of itemRef as text)
      end if
    end repeat
  end if
end tell
set AppleScript's text item delimiters to linefeed
outputLines as text
'''
