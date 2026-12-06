#!/usr/bin/env python3
"""Build a read-only inventory from common Python and Node.js manifests."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path

try:
    from .safe_fs import iter_regular_files, read_text_beneath
except ImportError:
    from safe_fs import iter_regular_files, read_text_beneath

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
    ecosystem: str = "python"


@dataclass(frozen=True)
class OptionalTool:
    name: str
    purpose: str
    available: bool
    path: str | None


@dataclass
class Inventory:
    dependencies: list[Dependency]
    locked_dependencies: list[Dependency]
    warnings: list[str]
    optional_tools: list[OptionalTool]


def detect_optional_tools() -> list[OptionalTool]:
    """Report optional terminal integration commands available on PATH."""
    tools = (
        ("kitty", "Terminal window and visual runtime"),
        ("kitten", "Kitty image display utility"),
    )
    detected = []
    for name, purpose in tools:
        path = shutil.which(name)
        detected.append(OptionalTool(
            name=name,
            purpose=purpose,
            available=path is not None,
            path=path,
        ))
    return detected


def parse_requirement(value: str, source: str, group: str) -> Dependency | None:
    line = value.strip()
    if not line or line.startswith("#") or line.startswith("-"):
        return None
    if re.match(r"(?i)^(?:https?|git\+https?|ssh|file):", line) or line.startswith(("./", "../", "/")):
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
        ecosystem="python",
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
        content = read_text_beneath(root, path)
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
        data = tomllib.loads(read_text_beneath(root, path))
    except (OSError, UnicodeError, tomllib.TOMLDecodeError) as exc:
        warnings.append(f"{relative}: could not parse TOML ({type(exc).__name__})")
        return []

    project = data.get("project", {})
    if not isinstance(project, dict):
        warnings.append(f"{relative}: expected project to be a TOML table")
        return []

    declarations: list[tuple[str, object]] = []

    base_dependencies = project.get("dependencies", [])
    if isinstance(base_dependencies, list):
        declarations.extend(
            ("project.dependencies", item) for item in base_dependencies
        )
    else:
        warnings.append(f"{relative}: project.dependencies must be an array")

    optional_dependencies = project.get("optional-dependencies", {})
    if isinstance(optional_dependencies, dict):
        for group, items in sorted(optional_dependencies.items()):
            if not isinstance(items, list):
                warnings.append(
                    f"{relative}: optional-dependencies.{group} must be an array"
                )
                continue
            declarations.extend(
                (f"optional-dependencies.{group}", item) for item in items
            )
    else:
        warnings.append(
            f"{relative}: project.optional-dependencies must be a table"
        )

    dependencies = []
    for group, value in declarations:
        if not isinstance(value, str):
            warnings.append(f"{relative}: ignored non-string dependency in {group}")
            continue
        dependency = parse_requirement(value, relative, group)
        if dependency:
            dependencies.append(dependency)
        else:
            warnings.append(
                f"{relative}: ignored unsupported dependency declaration in {group}"
            )
    return dependencies


def read_package_json(path: Path, root: Path, warnings: list[str]) -> list[Dependency]:
    relative = path.relative_to(root).as_posix()
    try:
        data = json.loads(read_text_beneath(root, path))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        warnings.append(f"{relative}: could not parse JSON ({type(exc).__name__})")
        return []
    if not isinstance(data, dict):
        warnings.append(f"{relative}: expected a JSON object")
        return []

    dependencies: list[Dependency] = []
    groups = (
        ("dependencies", "dependencies"),
        ("devDependencies", "devDependencies"),
        ("optionalDependencies", "optionalDependencies"),
        ("peerDependencies", "peerDependencies"),
    )
    for field, group in groups:
        values = data.get(field, {})
        if not isinstance(values, dict):
            warnings.append(f"{relative}: ignored non-object {field}")
            continue
        for name, requirement in sorted(values.items()):
            if not isinstance(name, str) or not isinstance(requirement, str):
                warnings.append(f"{relative}: ignored invalid dependency entry in {field}")
                continue
            if requirement.strip().lower().startswith("npm:"):
                warnings.append(
                    f"{relative}: npm alias declaration for {name!r} is retained as declared; "
                    "target package identity is not resolved"
                )
            dependencies.append(Dependency(
                name=name,
                requirement=requirement,
                marker="",
                source=relative,
                group=group,
                ecosystem="node",
            ))
    return dependencies


def package_name_from_lock_key(key: str) -> str | None:
    """Extract and validate the final npm package in a lockfile path."""
    marker = "node_modules/"
    if not isinstance(key, str) or not key.startswith(marker):
        return None

    segments = key.split("/")
    if any(segment in {"", ".", ".."} for segment in segments):
        return None

    def valid_name_part(value: str) -> bool:
        allowed = "abcdefghijklmnopqrstuvwxyz0123456789._-"
        return (
            bool(value)
            and value[0] in "abcdefghijklmnopqrstuvwxyz0123456789"
            and all(character in allowed for character in value)
        )

    index = 0
    final_name = None

    while index < len(segments):
        if segments[index] != "node_modules":
            return None
        index += 1

        if index >= len(segments):
            return None

        if segments[index].startswith("@"):
            scope = segments[index][1:]
            if not valid_name_part(scope):
                return None
            index += 1

            if index >= len(segments):
                return None

            package = segments[index]
            if not valid_name_part(package):
                return None

            final_name = f"@{scope}/{package}"
            index += 1
        else:
            package = segments[index]
            if not valid_name_part(package):
                return None

            final_name = package
            index += 1

        if len(final_name) > 214:
            return None

        if index < len(segments) and segments[index] != "node_modules":
            return None

    return final_name


def read_package_lock(path: Path, root: Path, warnings: list[str]) -> list[Dependency]:
    relative = path.relative_to(root).as_posix()
    try:
        data = json.loads(read_text_beneath(root, path))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        warnings.append(f"{relative}: could not parse JSON ({type(exc).__name__})")
        return []
    if not isinstance(data, dict):
        warnings.append(f"{relative}: expected a JSON object")
        return []

    lock_version = data.get("lockfileVersion")
    # bool is an int subclass in Python; require a genuine JSON integer.
    if type(lock_version) is not int or lock_version not in (2, 3):
        warnings.append(
            f"{relative}: unsupported or missing npm lockfileVersion {lock_version!r}; supported versions are 2 and 3"
        )
        return []

    packages = data.get("packages")
    if not isinstance(packages, dict):
        warnings.append(f"{relative}: npm lockfile has no supported 'packages' map")
        return []

    locked: list[Dependency] = []
    entries = []
    for key, metadata in packages.items():
        if not isinstance(key, str):
            warnings.append(f"{relative}: ignored package entry with a non-string path")
            continue
        entries.append((key, metadata))

    for key, metadata in sorted(entries, key=lambda entry: entry[0]):
        if not key:
            continue  # root project metadata, not an installed package
        if not isinstance(metadata, dict):
            warnings.append(f"{relative}: ignored invalid package metadata for {key!r}")
            continue
        name = package_name_from_lock_key(key)
        if not name:
            warnings.append(f"{relative}: ignored unsupported package path {key!r}")
            continue
        if metadata.get("link") is True:
            target = metadata.get("resolved")
            detail = f" (target {target!r})" if isinstance(target, str) else ""
            warnings.append(
                f"{relative}: workspace/link entry not resolved as a package: {key}{detail}"
            )
            continue
        actual_name = metadata.get("name")
        if actual_name is not None:
            if not isinstance(actual_name, str) or not actual_name.strip():
                warnings.append(f"{relative}: invalid package name metadata for {key!r}")
                continue
            if (
                package_name_from_lock_key(f"node_modules/{actual_name}")
                != actual_name
            ):
                warnings.append(
                    f"{relative}: invalid package name metadata for {key!r}"
                )
                continue
            if actual_name != name:
                warnings.append(
                    f"{relative}: package path {key!r} maps to {actual_name!r}; "
                    "possible npm alias, using lockfile package name"
                )
                name = actual_name
        version = metadata.get("version")
        if not isinstance(version, str) or not version.strip():
            warnings.append(f"{relative}: package entry has no valid version: {key}")
            continue
        groups = []
        if metadata.get("dev") is True:
            groups.append("dev")
        if metadata.get("optional") is True:
            groups.append("optional")
        if metadata.get("devOptional") is True:
            groups.append("devOptional")
        group = ",".join(groups) if groups else "locked"
        locked.append(Dependency(
            name=name,
            requirement=version,
            marker="",
            source=relative,
            group=group,
            ecosystem="node",
        ))
    return locked


def build_inventory(root: Path) -> Inventory:
    root = root.resolve()
    dependencies: list[Dependency] = []
    locked_dependencies: list[Dependency] = []
    warnings: list[str] = []
    candidates = sorted(
        path for path in iter_regular_files(root)
        if not any(part in SKIP_DIRS for part in path.relative_to(root).parts)
        and (
            path.name == "pyproject.toml"
            or path.name in {"package.json", "package-lock.json"}
            or (path.name.startswith("requirements") and path.suffix.lower() == ".txt")
        )
    )

    for path in candidates:
        if path.name == "pyproject.toml":
            dependencies.extend(read_pyproject(path, root, warnings))
        elif path.name == "package.json":
            dependencies.extend(read_package_json(path, root, warnings))
        elif path.name == "package-lock.json":
            locked_dependencies.extend(read_package_lock(path, root, warnings))
        else:
            dependencies.extend(read_requirements(path, root, warnings))

    sort_key = lambda item: (
        item.ecosystem.casefold(), item.source.casefold(), item.group.casefold(),
        item.name.casefold(), item.requirement, item.marker,
    )
    dependencies.sort(key=sort_key)
    locked_dependencies.sort(key=sort_key)
    return Inventory(
        dependencies=dependencies,
        locked_dependencies=locked_dependencies,
        warnings=warnings,
        optional_tools=detect_optional_tools(),
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Inventory Python declarations and Node.js package.json declarations "
            "plus npm package-lock.json packages."
        )
    )
    parser.add_argument("path", nargs="?", type=Path, default=Path.cwd(),
                        help="project directory (default: current directory)")
    parser.add_argument("--format", choices=("text", "json"), default="text",
                        help="output format (default: text)")
    args = parser.parse_args()

    if not args.path.is_dir():
        parser.error("path must be an existing directory")

    inventory = build_inventory(args.path)
    limitations = [
        "This inventory is not a vulnerability scan and does not generate a complete Software Bill of Materials (SBOM).",
        "Python transitive dependencies are not resolved.",
        "Requirements includes and editable/local references are not followed.",
        "Python support is limited to requirements*.txt and PEP 621 project dependency fields in pyproject.toml.",
        "Node.js declarations are read from package.json; npm lock support is limited to package-lock.json lockfileVersion 2 and 3.",
        "npm lockfile package entries are listed separately from package.json declarations; aliases, workspace links, and unsupported lockfile structures may require manual review.",
        "No package registry, network, installed environment, or vulnerability database is queried.",
        "Optional terminal integration detection checks command availability on PATH only; it does not validate versions, functionality, or configuration.",
    ]
    if args.format == "json":
        print(json.dumps({
            "dependencies": [asdict(item) for item in inventory.dependencies],
            "locked_dependencies": [asdict(item) for item in inventory.locked_dependencies],
            "warnings": inventory.warnings,
            "optional_tools": [asdict(item) for item in inventory.optional_tools],
            "limitations": limitations,
        }, indent=2))
    else:
        if inventory.dependencies:
            print("Declared dependencies:")
            for item in inventory.dependencies:
                spec = item.requirement or "(no version constraint)"
                marker = f"; {item.marker}" if item.marker else ""
                print(
                    f"{item.ecosystem}: {item.name} {spec}{marker} "
                    f"[{item.source} :: {item.group}]"
                )
        else:
            print("No supported declared dependency manifests found.")
        if inventory.locked_dependencies:
            print("Locked npm packages:")
            for item in inventory.locked_dependencies:
                print(
                    f"{item.name} {item.requirement} "
                    f"[{item.source} :: {item.group}]"
                )
        print("Optional terminal integration:")
        for item in inventory.optional_tools:
            status = (
                f"available ({item.path})"
                if item.available and item.path
                else "not found"
            )
            print(f"{item.name}: {status} — {item.purpose}")

        for warning in inventory.warnings:
            print(f"Warning: {warning}", file=sys.stderr)
        print(f"Declared entries: {len(inventory.dependencies)}")
        print(f"Locked npm entries: {len(inventory.locked_dependencies)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
