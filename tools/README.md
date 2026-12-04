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
