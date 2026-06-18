# Solopreneur CRM

Solopreneur CRM is a privacy-first local CRM template for people who want a small, agent-readable pipeline without adopting a cloud CRM.

The core pattern is simple:

- An Excel workbook is the canonical source of truth.
- Markdown notes can hold richer local context, but are private and ignored by git.
- Apple Reminders are derived follow-up state.
- Agents can help update and audit the pipeline by following explicit operating rules.
- Reminder syncs are dry-run first.

This repo contains only synthetic example data. Do not copy private CRM data into the repository.

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .

solopreneur-crm create-template --output examples/solopreneur_crm_template.xlsx
solopreneur-crm scan .
solopreneur-crm reminders --config config.example.json
```

The `reminders` command prints a plan by default. It does not write to Apple Reminders unless `--apply` is provided.

## Apply Reminders

On macOS, after reviewing the dry-run plan:

```bash
solopreneur-crm reminders --config config.example.json --apply --replace-existing --delete-obsolete
```

Use `--record-completed` only when you want completed generated reminders written back to the workbook as interaction rows. This can update the workbook even when Apple Reminders is otherwise in dry-run mode.

## Workbook Tabs

- `Dashboard`: rollups and operating summary.
- `Contacts`: canonical account/contact pipeline.
- `Interactions`: dated touchpoints and outcomes.
- `Outreach`: planned outreach steps.
- `Lists`: validation values and status definitions.
- `Guide`: concise operating guidance for humans and agents.

## Privacy Rules

The `.gitignore` blocks common private data files, including real workbooks, backups, notes, logs, exports, secrets, and local config.

The scanner checks for common sensitive strings such as emails, URLs, phone numbers, and auth-material-looking text. It is a guardrail, not a guarantee. Review before publishing.

## Development

```bash
python -m unittest discover -s tests
python scripts/generate_template.py --output examples/solopreneur_crm_template.xlsx
```

## License

Apache-2.0. See `LICENSE` and `NOTICE`.
