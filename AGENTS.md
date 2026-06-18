# Agent Operating Instructions

This repository is a generic, sanitized local CRM template.

- Read `README.md` and `docs/privacy-model.md` before updating CRM data or automation logic.
- Treat the workbook as the canonical source of truth.
- Treat Apple Reminders as derived state that can be regenerated.
- Do not commit real CRM workbooks, notes, logs, backups, emails, phone numbers, URLs, credentials, or private company/customer context.
- Default to dry-run behavior for reminders. Use `--apply` only in an interactive, user-approved session.
- Do not put sensitive details in generated reminder titles or notes.
- Use the configured default follow-up time when a workbook row has a follow-up date but no explicit time.
- Scheduled meetings should be handled through the user's calendar, not inferred from reminders.
- Keep examples synthetic and obviously fake.
