# Tools

**HOF Developer Security Toolkit (DST)** is a developer security product
by Hash Over Flow. These utilities form its open-source foundation.

Small, maintainable utilities and automation for secure engineering and
operational workflows.

## Requirements

- Python 3.11 or newer.
- Python standard library only; no third-party packages are required.

## Available utilities

### Repository secret-hygiene scanner

`repo_hygiene.py` performs a local, read-only heuristic scan for a limited set
of common secret-like patterns. It reports paths, line numbers, and rule names;
matched values are never printed.

```bash
python3 tools/repo_hygiene.py .
python3 -m unittest discover -s tools/tests -v
```

Exit codes: `0` when no configured patterns are detected, `1` when potential
findings require review. Invalid input paths are rejected by the command-line
parser.

The scanner is not a replacement for dedicated secret scanning. It does not
inspect Git history, binary files, archives, ignored-file rules, or all
credential formats. Review every finding manually.

### Python and Node.js dependency inventory

`dependency_inventory.py` creates a local, read-only inventory from:

- Python `requirements*.txt` and PEP 621 dependency fields in `pyproject.toml`.
- Node.js dependency groups in `package.json`.
- npm locked package entries in `package-lock.json` lockfile versions 2 and 3.

It uses only the Python standard library. It does not install packages or
access the network.

```bash
python3 tools/dependency_inventory.py .
python3 tools/dependency_inventory.py . --format json
```

Declared dependencies and locked npm packages are reported separately.
Records include ecosystem, package name, declared constraint or locked
version, source path, and group. npm lockfile entries include transitive
packages where represented in the supported `packages` map.

This is an inventory, not a vulnerability scan or complete Software Bill
of Materials. It does not resolve Python transitive dependencies, inspect
installed environments, follow requirements include/editable directives,
support npm lockfile versions other than 2 and 3, or query package registries
and vulnerability databases.

Workspace/link entries are not resolved. npm alias declarations are retained
as declared; when lockfile metadata identifies a different package name, that
lockfile name is used and a warning is emitted. Package names inferred from
lockfile paths are not a complete alias or workspace resolver. Review warnings
and limitations before relying on the output.

## Contribution requirements

Each tool should include:
- A clear purpose and supported use cases
- Requirements and installation instructions
- Safe defaults and input validation
- Usage examples and expected output
- Tests or validation steps
- License and attribution information, where applicable

Do not add tools that enable unauthorized access, destructive activity, or
scope violations. Never commit secrets or sensitive operational data.

### Infrastructure as Code (IaC) Security Analysis

`container_audit.py` performs read-only static analysis of Dockerfiles,
Containerfiles, Compose YAML, Podman Quadlet unit files, and Kubernetes YAML.
It reports severity, rule ID, file, line, explanation, and remediation. It does
not execute containers or contact registries or clusters.

```bash
python3 tools/container_audit.py .
python3 tools/container_audit.py . --format json
python3 -m pytest -q tools/tests/test_container_audit.py
```

PyYAML 6.x is required for YAML analysis. See
`docs/container-kubernetes-security-audit.md` for supported rules, menu wiring,
exit codes, usage, and limitations.
