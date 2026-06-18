# Apple Reminders Notes

Apple Reminders is useful as a lightweight derived task surface, but it is not the CRM source of truth.

## Dry Run First

Run:

```bash
solopreneur-crm reminders --config config.example.json
```

Review the planned create/delete/skip actions before using `--apply`.

## Generated Marker

Generated reminders include a marker in their notes:

```text
[solopreneur-crm:id=C-001:source=Contacts]
```

This lets the tool identify reminders it owns without touching unrelated personal reminders.

## Replace And Delete

Use:

```bash
solopreneur-crm reminders --config config.example.json --apply --replace-existing --delete-obsolete
```

- `--replace-existing` recreates generated reminders for current workbook rows.
- `--delete-obsolete` removes generated reminders whose source rows are no longer eligible.

## Completed Writeback

`--record-completed` appends completed generated reminders to the `Interactions` sheet. This is a workbook writeback and can happen even when Apple Reminders is otherwise in dry-run mode. Review the workbook afterward.

## Limitations

The Apple Reminders bridge uses macOS automation through `osascript`. macOS permissions, locked screens, or background execution can block writes. If apply mode fails, rerun an interactive dry run and inspect the error rather than repeatedly retrying unattended writes.
