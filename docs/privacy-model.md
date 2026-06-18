# Privacy Model

Solopreneur CRM is local-first. The public repository should contain tooling, templates, docs, and synthetic examples only.

## Private Data

Never commit:

- Real CRM workbooks or workbook backups.
- Markdown notes with customer, prospect, or partner context.
- Logs, exports, screenshots, call notes, meeting transcripts, or enriched prospect data.
- Email addresses, phone numbers, live URLs, tokens, private keys, or authentication material.
- Private company names or customer context.

## Source Of Truth

The workbook is canonical. Reminders are derived state and can be replaced from the workbook.

Markdown notes are optional local context. They should be referenced by filename from the workbook, but their contents should stay out of the public repo.

## Reminder Safety

Generated reminder text should be short and low context:

- Good: `Follow up with Riley Chen at Northstar Robotics`
- Risky: `Email person at example dot com about the confidential procurement link`

The sync command runs a privacy scan before creating reminder candidates. Rows with sensitive text in generated reminder content are skipped unless the configuration is changed. The reminder plan reports the source row that was skipped without printing the sensitive text.

## Publishing Checklist

Before publishing:

```bash
solopreneur-crm scan .
git status --short
```

Review every file that would be committed. The scanner is a helper, not a substitute for judgment.
