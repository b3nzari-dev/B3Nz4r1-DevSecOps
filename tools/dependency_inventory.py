#!/usr/bin/env python3
"""Build a read-only inventory from common Python dependency declarations."""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {
    ".git", ".venv", "venv", "node_modules", "__pycache__",
    ".pytest_cache", "dist", "build",
}
NAME_PATTERN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]+\])?\s*(.*)$")


@dataclass(frozen=True)
class Dependency:
    name: str
    requirement: str
    marker: str
    source: str
    group: str


@dataclass
class Inventory:
    dependencies: list[Dependency]
    warnings: list[str]


def parse_requirement(value: str, source: str, group: str) -> Dependency | None:
    line = value.strip()
    if not line or line.startswith("#") or line.startswith("-"):
        return None
    if re.match(r"(?i)^(?:https?|git\\+https?|ssh|file):", line) or line.startswith(("./", "../", "/")):
        return None

    # Remove ordinary trailing comments without damaging URL fragments.
    line = re.sub(r"\s+#.*$", "", line).strip()
    marker = ""
    if ";" in line:
        line, marker = (part.strip() for part in line.split(";", 1))

    match = NAME_PATTERN.match(line)
    if not match:
        return None

    name, requirement = match.groups()
    return Dependency(
        name=name,
        requirement=requirement.strip(),
        marker=marker,
        source=source,
        group=group,
    )


def logical_lines(content: str):
    pending = ""
    for raw_line in content.splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.endswith("\\"):
            pending += stripped[:-1] + " "
            continue
        yield pending + stripped
        pending = ""
    if pending:
        yield pending


def read_requirements(path: Path, root: Path, warnings: list[str]) -> list[Dependency]:
    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        warnings.append(f"{path.relative_to(root)}: could not read file ({type(exc).__name__})")
        return []

    found = []
    relative = path.relative_to(root).as_posix()
    for line_number, line in enumerate(logical_lines(content), start=1):
        if line.startswith(("-", "--")):
            if line.startswith(("-r ", "--requirement ", "-e ", "--editable ")):
                warnings.append(
                    f"{relative}: include/editable directive not followed or resolved (logical line {line_number})"
                )
            continue
        dependency = parse_requirement(line, relative, "requirements")
        if dependency:
            found.append(dependency)
    return found


def read_pyproject(path: Path, root: Path, warnings: list[str]) -> list[Dependency]:
    relative = path.relative_to(root).as_posix()
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, tomllib.TOMLDecodeError) as exc:
        warnings.append(f"{relative}: could not parse TOML ({type(exc).__name__})")
        return []

    project = data.get("project", {})
    declarations: list[tuple[str, object]] = []
    declarations.extend(("project.dependencies", item) for item in project.get("dependencies", []))
    for group, items in sorted(project.get("optional-dependencies", {}).items()):
        declarations.extend((f"optional-dependencies.{group}", item) for item in items)

    dependencies = []
    for group, value in declarations:
        if not isinstance(value, str):
            warnings.append(f"{relative}: ignored non-string dependency in {group}")
            continue
        dependency = parse_requirement(value, relative, group)
        if dependency:
            dependencies.append(dependency)
        else:
            warnings.append(f"{relative}: ignored unsupported dependency declaration in {group}")
    return dependencies


def build_inventory(root: Path) -> Inventory:
    root = root.resolve()
    dependencies: list[Dependency] = []
    warnings: list[str] = []
    candidates = sorted(
        path for path in root.rglob("*")
        if path.is_file()
        and not any(part in SKIP_DIRS for part in path.relative_to(root).parts)
        and (path.name == "pyproject.toml" or (
            path.name.startswith("requirements") and path.suffix.lower() == ".txt"
        ))
    )

    for path in candidates:
        if path.name == "pyproject.toml":
            dependencies.extend(read_pyproject(path, root, warnings))
        else:
            dependencies.extend(read_requirements(path, root, warnings))

    dependencies.sort(key=lambda item: (
        item.source.casefold(), item.group.casefold(), item.name.casefold(),
        item.requirement, item.marker,
    ))
    return Inventory(dependencies=dependencies, warnings=warnings)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Inventory Python dependencies from requirements*.txt and PEP 621 pyproject.toml files."
    )
    parser.add_argument("path", nargs="?", type=Path, default=Path.cwd(),
                        help="project directory (default: current directory)")
    parser.add_argument("--format", choices=("text", "json"), default="text",
                        help="output format (default: text)")
    args = parser.parse_args()

    if not args.path.is_dir():
        parser.error("path must be an existing directory")

    inventory = build_inventory(args.path)
    if args.format == "json":
        print(json.dumps({
            "dependencies": [asdict(item) for item in inventory.dependencies],
            "warnings": inventory.warnings,
            "limitations": [
                "This is a declaration inventory, not a vulnerability scan or complete SBOM.",
                "Transitive dependencies are not resolved.",
                "Requirements includes and editable/local references are not followed.",
                "Only requirements*.txt and PEP 621 project dependencies in pyproject.toml are read.",
            ],
        }, indent=2))
    else:
        if inventory.dependencies:
            for item in inventory.dependencies:
                spec = item.requirement or "(no version constraint)"
                marker = f"; {item.marker}" if item.marker else ""
                print(f"{item.name} {spec}{marker} [{item.source} :: {item.group}]")
        else:
            print("No supported Python dependency declarations found.")
        for warning in inventory.warnings:
            print(f"Warning: {warning}", file=sys.stderr)
        print(f"Inventory entries: {len(inventory.dependencies)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
