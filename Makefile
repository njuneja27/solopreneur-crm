PYTHON ?= python3
PYTHONPATH ?= src

.PHONY: test scan template

test:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m unittest discover -s tests

scan:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/privacy_scan.py

template:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/generate_template.py --output examples/solopreneur_crm_template.xlsx
