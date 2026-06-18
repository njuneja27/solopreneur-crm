#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from solopreneur_crm.workbook import create_template


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="examples/solopreneur_crm_template.xlsx")
    args = parser.parse_args()
    path = create_template(ROOT / args.output)
    print(f"Created {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
