# Setup

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Create A Workbook

```bash
solopreneur-crm create-template --output my_crm.xlsx
```

Copy `config.example.json` to `config.json`, then edit:

- `tracker_path`
- `workbook_filename`
- `reminders_list_name`
- `default_reminder_time`
- `active_statuses`
- `excluded_statuses`

Keep `config.json` local. It is ignored by git.

## Validate Before Publishing

```bash
solopreneur-crm scan .
solopreneur-crm validate-workbook --config config.json
python -m unittest discover -s tests
```
