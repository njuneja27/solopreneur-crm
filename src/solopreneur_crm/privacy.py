from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re


DEFAULT_EXCLUDED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
}

DEFAULT_EXCLUDED_NAMES = {
    ".gitignore",
    "LICENSE",
    "NOTICE",
    "config.example.json",
}

DEFAULT_EXCLUDED_SUFFIXES = {
    ".xlsx",
    ".xls",
    ".xlsm",
    ".pyc",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".pdf",
}


@dataclass(frozen=True)
class ScanFinding:
    path: Path
    line_number: int
    pattern: str
    excerpt: str


def compile_patterns(patterns: list[str] | tuple[str, ...]) -> list[re.Pattern[str]]:
    return [re.compile(pattern, re.IGNORECASE) for pattern in patterns]


def has_sensitive_text(text: str, patterns: list[re.Pattern[str]]) -> bool:
    return any(pattern.search(text) for pattern in patterns)


def scan_text(text: str, patterns: list[re.Pattern[str]]) -> list[tuple[str, str]]:
    findings: list[tuple[str, str]] = []
    for pattern in patterns:
        for match in pattern.finditer(text):
            findings.append((pattern.pattern, match.group(0)))
    return findings


def scan_path(path: Path, patterns: list[re.Pattern[str]]) -> list[ScanFinding]:
    findings: list[ScanFinding] = []
    if path.is_file():
        return _scan_file(path, patterns)

    for child in sorted(path.rglob("*")):
        if any(part in DEFAULT_EXCLUDED_DIRS for part in child.parts):
            continue
        if child.name in DEFAULT_EXCLUDED_NAMES:
            continue
        if not child.is_file() or child.suffix.lower() in DEFAULT_EXCLUDED_SUFFIXES:
            continue
        findings.extend(_scan_file(child, patterns))
    return findings


def _scan_file(path: Path, patterns: list[re.Pattern[str]]) -> list[ScanFinding]:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return []

    findings: list[ScanFinding] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        if "privacy-scan: allow" in line:
            continue
        for pattern, excerpt in scan_text(line, patterns):
            findings.append(
                ScanFinding(
                    path=path,
                    line_number=line_number,
                    pattern=pattern,
                    excerpt=excerpt[:120],
                )
            )
    return findings
