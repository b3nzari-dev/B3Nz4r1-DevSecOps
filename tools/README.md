# Tools

Small, maintainable utilities and automation for secure engineering and
operational workflows.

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

### Python dependency inventory

`dependency_inventory.py` creates a local, read-only inventory from
`requirements*.txt` and PEP 621 dependency fields in `pyproject.toml`.
It uses only the Python standard library and does not install packages or
access the network.

```bash
python3 tools/dependency_inventory.py .
python3 tools/dependency_inventory.py . --format json
```

The inventory records declared package names, version constraints, environment
markers, source paths, and groups. It is not a vulnerability scan or complete
SBOM; it does not resolve transitive dependencies or follow include/editable
requirements directives. Review warnings and unsupported syntax manually.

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
