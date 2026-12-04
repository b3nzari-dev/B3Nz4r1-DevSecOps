# Dependency and Software Supply-Chain Review

## Objective

Learn to inventory declared Python and Node.js dependencies and review the
inputs that influence a project's software supply chain without installing
packages or contacting external services.

## Scope and safety

- Work on a project directory you own or are authorized to inspect.
- The inventory utility is local and read-only.
- It does not install, upgrade, execute, or download packages.
- Do not paste private repository contents or credentials into public reports.
- Review dependency declarations and lockfiles manually; this lab does not
  verify package authenticity or known vulnerabilities.

## Prerequisites

- Python 3.11 or newer (uses standard-library `tomllib`).
- A local project containing supported Python manifests, `package.json`,
  and/or an npm `package-lock.json` using lockfile version 2 or 3.

## Procedure

From the repository root:

```bash
python3 tools/dependency_inventory.py .
python3 tools/dependency_inventory.py . --format json
```

The utility inventories Python declarations from `requirements*.txt` and
PEP 621 `project.dependencies` / `project.optional-dependencies` fields in
`pyproject.toml`. It inventories Node.js declarations from the four standard
dependency groups in `package.json`. It separately lists npm locked packages
from the `packages` map in `package-lock.json` lockfile versions 2 and 3.

Records include package names, declared constraints or locked versions,
source paths, and groups. npm lockfile package entries include transitive
packages represented in the lockfile.

## Manual review checklist

- [ ] Confirm each direct dependency is needed.
- [ ] Check whether version constraints are intentional and sufficiently bounded.
- [ ] Compare declared Node.js dependencies with the npm lockfile.
- [ ] Identify unpinned or overly broad requirements for further review.
- [ ] Review package sources, workspace links, and registries separately.
- [ ] Review Python transitive dependencies with an appropriate tool and trusted
      vulnerability data source when available.
- [ ] Record the review date, scope, evidence, and unresolved risks.

## Limitations

This is an inventory, not a vulnerability scanner, package resolver, or
complete Software Bill of Materials. It does not inspect installed
environments, resolve Python transitive dependencies, parse every requirements
extension, follow include/editable directives, inspect Poetry-specific
configuration, support npm lockfile version 1, resolve workspace/link entries,
or query vulnerability databases. A clean report does not mean dependencies
are safe.

Review warnings and unsupported syntax manually. Declared dependencies and
locked npm package entries are distinct datasets and should not be conflated.
npm aliases are retained as declared; differing lockfile package names produce
a warning. Workspace/link targets are not followed or resolved.

## Cleanup

The utility does not create files by default. If you redirect output to a
file, store it in an appropriate project review location and remove temporary
copies according to your organization's retention policy.

## Lab record

Record the project scope, command used, inventory date, declared and locked
dependency counts, warnings, manual review decisions, and limitations. Do not
record secrets or private package credentials.
