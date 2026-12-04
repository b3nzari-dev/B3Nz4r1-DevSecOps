# Dependency and Software Supply-Chain Review

## Objective

Learn to inventory declared Python dependencies and review the inputs that
influence a project's software supply chain without installing packages or
contacting external services.

## Scope and safety

- Work on a project directory you own or are authorized to inspect.
- The inventory utility is local and read-only.
- It does not install, upgrade, execute, or download packages.
- Do not paste private repository contents or credentials into public reports.
- Review dependency declarations and lockfiles manually; this lab does not
  verify package authenticity or known vulnerabilities.

## Prerequisites

- Python 3.11 or newer (uses the standard-library `tomllib` module).
- A local project containing `requirements*.txt` or a PEP 621
  `pyproject.toml`.

## Procedure

From the repository root:

```bash
python3 tools/dependency_inventory.py .
python3 tools/dependency_inventory.py . --format json
```

The utility inventories declared dependencies from `requirements*.txt`
and the `project.dependencies` / `project.optional-dependencies` fields
in `pyproject.toml`. It records package names, declared version constraints,
environment markers, source paths, and dependency groups.

## Manual review checklist

- [ ] Confirm each direct dependency is needed.
- [ ] Check whether version constraints are intentional and sufficiently bounded.
- [ ] Identify unpinned or overly broad requirements for further review.
- [ ] Review lockfiles and package-manager configuration separately.
- [ ] Confirm package sources and registries are expected.
- [ ] Review transitive dependencies with an appropriate tool and trusted
      vulnerability data source when available.
- [ ] Record the review date, scope, evidence, and unresolved risks.

## Limitations

This is a declaration inventory, not a vulnerability scanner, package
resolver, or complete Software Bill of Materials (SBOM). It does not resolve
transitive dependencies, inspect installed environments, parse every
requirements-file extension, follow include/editable directives, inspect
Poetry-specific configuration, parse JavaScript lockfiles, or query
vulnerability databases. A clean report does not mean dependencies are safe.

The tool supports a deliberately limited subset of common requirement
declarations. Review warnings and unsupported syntax manually.

## Cleanup

The utility does not create files by default. If you redirect output to a
file, store it in an appropriate project review location and remove temporary
copies according to your organization's retention policy.

## Lab record

Record the project scope, command used, inventory date, dependency count,
warnings, manual review decisions, and limitations. Do not record secrets or
private package credentials.
