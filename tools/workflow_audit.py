#!/usr/bin/env python3
"""Read-only, heuristic security auditor for GitHub Actions workflows."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

try:
    from .safe_fs import iter_regular_files, read_text_beneath
except ImportError:
    from safe_fs import iter_regular_files, read_text_beneath

WORKFLOW_DIR = Path(".github/workflows")
MAX_FILE_BYTES = 1_048_576
SHA_RE = re.compile(r"^[0-9a-fA-F]{40}$")
KEY_RE = re.compile(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$")
USES_RE = re.compile(r"^\s*(?:-\s*)?uses\s*:\s*(.*?)\s*(?:#.*)?$")
UNTRUSTED_RE = re.compile(
    r"\$\{\{\s*"
    r"(?:github\.event\.[A-Za-z0-9_.-]+"
    r"|github\.(?:head_ref|base_ref|event_name))"
    r"\s*\}\}"
)
SECRET_RE = re.compile(r"\$\{\{\s*secrets\.[A-Za-z_][A-Za-z0-9_]*\s*\}\}")


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    rule_id: str
    severity: str
    message: str
    remediation: str


def strip_comment(line: str) -> str:
    """Remove YAML comments outside simple quoted strings."""
    quote = None
    escaped = False
    for index, char in enumerate(line):
        if escaped:
            escaped = False
            continue
        if char == "\\" and quote == '"':
            escaped = True
            continue
        if quote:
            if char == quote:
                quote = None
        elif char in ("'", '"'):
            quote = char
        elif char == "#" and (index == 0 or line[index - 1].isspace()):
            return line[:index]
    return line


def indentation(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def key_value(line: str) -> tuple[str, str] | None:
    match = KEY_RE.match(line.strip())
    return match.groups() if match else None


def audit_workflow(path: Path, root: Path | None = None) -> list[Finding]:
    scan_root = Path(root).resolve() if root is not None else path.parent.resolve()
    try:
        raw_lines = read_text_beneath(
            scan_root, path, max_bytes=MAX_FILE_BYTES
        ).splitlines()
    except (OSError, UnicodeError, ValueError) as exc:
        display = (
            path.relative_to(scan_root).as_posix()
            if path.is_absolute() and path.is_relative_to(scan_root)
            else path.as_posix()
        )
        return [Finding(
            display, 1, "WFA000", "MEDIUM",
            f"Workflow could not be inspected ({type(exc).__name__}).",
            "Check file encoding, permissions, and size."
        )]

    display_path = path.relative_to(scan_root).as_posix() if path.is_absolute() else path.as_posix()
    lines = [strip_comment(line).rstrip() for line in raw_lines]
    findings: list[Finding] = []

    def add(number: int, rule: str, severity: str, message: str, fix: str) -> None:
        findings.append(Finding(
            display_path, number, rule, severity, message, fix
        ))

    # Locate active top-level workflow permissions and trigger sections.
    root_permissions = []
    root_on = []
    for index, line in enumerate(lines):
        if not line.strip() or indentation(line) != 0:
            continue
        pair = key_value(line)
        if pair:
            key, value = pair
            if key == "permissions":
                root_permissions.append((index, value))
            elif key == "on":
                root_on.append((index, value))

    if not root_permissions:
        add(
            1, "WFA007", "MEDIUM",
            "No explicit workflow-level permissions block was found.",
            "Declare the minimum required token permissions at workflow level."
        )

    # Inspect permissions mappings at workflow and job scope.
    permission_sections = []
    for index, line in enumerate(lines):
        if not line.strip():
            continue
        pair = key_value(line)
        if not pair or pair[0] != "permissions":
            continue
        parent_indent = indentation(line)
        value = pair[1].strip()

        if value.strip("\'\"").lower() == "write-all":
            add(
                index + 1, "WFA001", "HIGH",
                "The workflow or job grants write-all token permissions.",
                "Replace write-all with the smallest set of required scopes."
            )
        elif value.startswith("{") and re.search(
            r"""['"]?[A-Za-z0-9_-]+['"]?\s*:\s*['"]?write['"]?""",
            value,
            re.IGNORECASE,
        ):
            add(
                index + 1, "WFA002", "HIGH",
                "An inline permissions mapping grants write access.",
                "Review each scope and retain only necessary write permissions."
            )

        if not value or value in ("|", ">"):
            permission_sections.append((index, parent_indent))

    for start, parent_indent in permission_sections:
        for index in range(start + 1, len(lines)):
            line = lines[index]
            if line.strip() and indentation(line) <= parent_indent:
                break
            pair = key_value(line)
            if not pair:
                continue
            scope, access = pair
            if access.strip().lower() != "write":
                continue
            severity = "HIGH" if scope in {
                "contents", "actions", "id-token", "packages"
            } else "MEDIUM"
            add(
                index + 1, "WFA002", severity,
                f"Permission scope '{scope}' grants write access.",
                "Confirm this write scope is required; use read or none otherwise."
            )

    # pull_request_target is only a trigger when declared under top-level on.
    for start, value in root_on:
        if "pull_request_target" in value:
            add(
                start + 1, "WFA003", "HIGH",
                "The workflow declares the pull_request_target trigger.",
                "Avoid checking out or executing untrusted pull-request code with privileged credentials."
            )
        if value in ("", "{"):
            for index in range(start + 1, len(lines)):
                line = lines[index]
                if line.strip() and indentation(line) == 0:
                    break
                pair = key_value(line)
                if pair and indentation(line) > 0 and pair[0] == "pull_request_target":
                    add(
                        index + 1, "WFA003", "HIGH",
                        "The workflow declares the pull_request_target trigger.",
                        "Avoid checking out or executing untrusted pull-request code with privileged credentials."
                    )

    # Inspect action references and checkout configuration.
    for index, line in enumerate(lines):
        match = USES_RE.match(line)
        if not match:
            continue

        reference = match.group(1).strip().strip("'\"")
        if reference.startswith("./"):
            pass
        elif reference.startswith("docker://"):
            if not re.fullmatch(
                r"docker://.+@sha256:[0-9a-fA-F]{64}",
                reference,
            ):
                add(
                    index + 1, "WFA005", "MEDIUM",
                    f"Docker action image '{reference}' is not digest-pinned.",
                    "Pin the container image to a verified immutable digest."
                )
        elif "@" not in reference:
            add(
                index + 1, "WFA008", "MEDIUM",
                f"Action reference '{reference}' has no version.",
                "Use a reviewed full 40-character commit SHA."
            )
        elif not SHA_RE.fullmatch(reference.rsplit("@", 1)[1]):
            add(
                index + 1, "WFA005", "MEDIUM",
                f"Action '{reference}' uses a tag or non-SHA reference.",
                "Pin the action to a reviewed full commit SHA and document its upstream version."
            )

        if reference.split("@", 1)[0].lower() == "actions/checkout":
            step_indent = indentation(line)
            if not re.match(r"^\s*-\s+", line):
                for previous in reversed(lines[:index]):
                    if (
                        previous.strip()
                        and re.match(r"^\s*-\s+", previous)
                        and indentation(previous) < step_indent
                    ):
                        step_indent = indentation(previous)
                        break

            credentials_disabled = False
            for later in lines[index + 1:]:
                if (
                    later.strip()
                    and re.match(r"^\s*-\s+", later)
                    and indentation(later) <= step_indent
                ):
                    break
                pair = key_value(later)
                if pair and pair[0] == "persist-credentials":
                    credentials_disabled = pair[1].strip().lower() == "false"
                    break
            if not credentials_disabled:
                add(
                    index + 1, "WFA006", "MEDIUM",
                    "Checkout credentials are not explicitly disabled.",
                    "Set persist-credentials: false unless later authenticated Git operations are required."
                )

    # Inspect shell scripts for direct expression interpolation.
    run_re = re.compile(r"^\s*(?:-\s+)?run\s*:\s*(.*)$")

    for index, line in enumerate(lines):
        match = run_re.match(line)
        if not match:
            continue

        run_indent = indentation(line)
        key_indent = run_indent + (
            2 if re.match(r"^\s*-\s+", line) else 0
        )
        script_lines = [match.group(1)]

        # Only deeper-indented lines belong to a YAML run block.
        # Sibling keys such as env: and shell: are excluded.
        for later in lines[index + 1:]:
            if later.strip() and indentation(later) <= key_indent:
                break
            script_lines.append(later)

        script = "\n".join(script_lines)

        if UNTRUSTED_RE.search(script):
            add(
                index + 1, "WFA004", "HIGH",
                "Untrusted GitHub event data is interpolated directly into a shell script.",
                "Pass untrusted values through environment variables and quote them; do not embed expressions in shell source."
            )

        if SECRET_RE.search(script):
            add(
                index + 1, "WFA009", "MEDIUM",
                "A secret is interpolated directly into a shell script.",
                "Prefer an environment variable for the secret and quote its use."
            )

    # Stable, deterministic output.
    unique = {}
    for finding in findings:
        unique.setdefault((finding.line, finding.rule_id), finding)
    return sorted(
        unique.values(),
        key=lambda item: (item.line, item.rule_id)
    )


def discover_workflows(root: Path) -> list[Path]:
    root = Path(root).resolve()
    try:
        return sorted(
            path for path in iter_regular_files(root)
            if path.relative_to(root).parts[:2] == (".github", "workflows")
            and path.suffix.lower() in {".yml", ".yaml"}
        )
    except (OSError, ValueError):
        return []


def audit_tree(root: Path) -> list[Finding]:
    root = root.resolve()
    results = []
    for path in discover_workflows(root):
        results.extend(audit_workflow(path, root))
    return results


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only heuristic security audit of GitHub Actions workflows."
    )
    parser.add_argument("path", nargs="?", type=Path, default=Path.cwd())
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()

    if not args.path.is_dir():
        parser.error("path must be an existing directory")

    workflows = discover_workflows(args.path.resolve())
    findings = audit_tree(args.path)

    if args.format == "json":
        print(json.dumps({
            "tool": "HOF Developer Security Toolkit",
            "auditor": "workflow_audit",
            "workflow_count": len(workflows),
            "finding_count": len(findings),
            "findings": [asdict(item) for item in findings],
            "limitations": [
                "Uses heuristic text analysis, not a complete YAML parser.",
                "Does not evaluate reusable workflows or composite actions.",
                "Does not calculate effective permissions inherited from organizations or repositories.",
                "Does not prove that a workflow is exploitable.",
                "No findings does not prove workflow security."
            ]
        }, indent=2))
    else:
        for item in findings:
            print(
                f"{item.path}:{item.line}: {item.severity} "
                f"{item.rule_id} — {item.message}"
            )
            print(f"  Remediation: {item.remediation}")

        if findings:
            print(f"\n{len(findings)} finding(s) across {len(workflows)} workflow(s).")
        else:
            print(f"WORKFLOW SECURITY AUDIT\nPASS\nNo configured security risk patterns detected.")
            print("Assessment method: Static heuristic analysis.")

    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
