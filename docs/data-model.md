# Data Model

## Contacts

`Contacts` is the canonical pipeline table.

Required columns:

- `Contact ID`: stable unique identifier, such as `C-001`.
- `Company`
- `Person`
- `Status`
- `Priority`
- `Last Contact Date`
- `Next Follow Up Date`
- `Next Action`

Optional columns:

- `Role`
- `Email`
- `Phone`
- `Owner`
- `Source`
- `Notes File`
- `Tags`

## Interactions

`Interactions` records dated touchpoints. Completed generated reminders can be written back here.

Important columns:

- `Interaction ID`
- `Contact ID`
- `Date`
- `Channel`
- `Summary`
- `Outcome`
- `Next Action`
- `Next Follow Up Date`
- `Reminder Eligible`
- `Sensitive OK`

## Outreach

`Outreach` tracks planned steps. Rows with `Reminder Eligible = Yes`, an active status, and a due date can produce reminder candidates.

If a contact-level follow-up and an outreach step land on the same date for the same contact, the reminder plan reports a warning. It does not suppress either reminder automatically.

## Status Rules

Active and excluded statuses are configured in `config.example.json`.

`Demo Scheduled` is excluded by default because scheduled meetings should live in the calendar, not in generated CRM reminders.
