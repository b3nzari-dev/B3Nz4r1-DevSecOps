#!/usr/bin/env python3
"""Read-only, local secret-pattern scanner for repository hygiene reviews."""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path

try:
    from .safe_fs import iter_regular_files, read_bytes_beneath
except ImportError:
    from safe_fs import iter_regular_files, read_bytes_beneath

MAX_FILE_BYTES = 1_048_576
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", "dist", "build"}
TEXT_SUFFIXES = {
    ".txt", ".md", ".rst", ".py", ".js", ".ts", ".tsx", ".jsx", ".json",
    ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf", ".sh", ".bash",
    ".env", ".properties", ".sql", ".xml", ".html", ".css", ".pem", ".key",
}

PATTERNS = (
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("aws-access-key-id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b")),
    ("generic-secret-assignment", re.compile(
        r"(?i)\b(?:api[_-]?(?:key|token)|access[_-]?token|client[_-]?secret|password|secret)\b"
        r"\s*[:=]\s*['\"]?([A-Za-z0-9/+=_.-]{12,})"
    )),
)


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    rule: str


def scan_file(path: Path, root: Path) -> list[Finding]:
    try:
        data = read_bytes_beneath(root, path, MAX_FILE_BYTES)
        if b"\x00" in data:
            return []
        content = data.decode("utf-8")
    except (OSError, UnicodeError, ValueError):
        return []

    findings: list[Finding] = []
    for line_number, line in enumerate(content.splitlines(), start=1):
        for rule, pattern in PATTERNS:
            if pattern.search(line):
                findings.append(Finding(path.relative_to(root).as_posix(), line_number, rule))
    return findings


def scan_tree(root: Path) -> list[Finding]:
    root = root.resolve()
    findings: list[Finding] = []
    for path in sorted(iter_regular_files(root)):
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES and path.name not in {".env", ".env.example"}:
            continue
        findings.extend(scan_file(path, root))
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scan a local repository for common secret-like patterns; values are never printed."
    )
    parser.add_argument("path", nargs="?", type=Path, default=Path.cwd(), help="repository directory (default: current directory)")
    args = parser.parse_args()
    if not args.path.is_dir():
        parser.error("path must be an existing directory")

    findings = scan_tree(args.path)
    if findings:
        for item in findings:
            print(f"{item.path}:{item.line}: {item.rule} (review locally; value redacted)")
        print(f"Review required: {len(findings)} potential finding(s).")
        return 1
    print("No configured secret patterns detected.")
    print("Assessment method: Static heuristic analysis.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
