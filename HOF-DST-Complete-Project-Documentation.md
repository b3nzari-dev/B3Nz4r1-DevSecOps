# HOF DST V1.3
## Complete Project Documentation
### Hash Over Flow — Developer Security Toolkit

**Project:** HOF DST (Hash Over Flow — Developer Security Toolkit)  
**Document type:** Project history, architecture, user guide, engineering record and operations manual  
**Document revision:** 1.0  
**Documentation date:** 6 December 2026  
**Release line:** V1.3  
**Recorded development branch:** `v1.3-development`  
**Recorded release-builder commit:** `8c62a7fa2402e8b8200acb172e5dca9d0724b47e`  
**Copyright:** Copyright (c) 2026 B3Nz4R1-DevSecOps  
**License:** GNU GPL-3.0-or-later

> HOF DST is built around a simple engineering principle: make useful defensive security checks accessible, understandable, repeatable and safe to run. The toolkit is intended to help developers and operators inspect the software and configuration they control—not to replace professional security review or claim that a clean scan proves a system secure.

![HOF DST V1.3 main terminal interface](HOF-DST-Documentation-assets/hof-dst-main-menu.png)

*Figure 1. The HOF DST V1.3 main terminal interface. The menu names below reproduce the supplied application menu.*

---

## Document status and evidence standard

This manual consolidates the V1.3 source excerpts supplied during this documentation session, the dedicated container-audit documentation and bundle, the V1.3 release and installer records, the recorded test results, and the project decisions retained from the engineering work.

The following evidence labels are used throughout:

- **Source-confirmed:** visible in the supplied `cli/hof-dst-menu.sh` or `tools/dependency_inventory.py` source, or in the container-audit source/documentation bundle.
- **Recorded verification:** a result supplied from actual terminal runs during the project work. It is not represented as a fresh test performed while writing this document.
- **Design/intent:** an approved product decision, user-interface statement or project direction.
- **Boundary:** an explicit limitation that must remain visible so users do not infer capabilities that are not implemented.

The working Kali repository itself was not mounted in this documentation environment. Accordingly, details that are not visible in the supplied source or records are described conservatively. In particular, the Dependency Inventory source explicitly says that it does not produce a complete SBOM. If a separate SBOM exporter exists outside the reviewed files, its format, schema, fields and tests should be added in a later evidence-backed revision rather than assumed here.

## Contents

1. Project overview and purpose  
2. Project evolution and engineering decisions  
3. Product menu and operating model  
4. Tool 1 — HoFPI Package Inspector  
5. Tool 2 — Repository Hygiene  
6. Tool 3 — Dependency Inventory and software supply-chain visibility  
7. Tool 4 — Workflow Security Audit  
8. Tool 5 — Ensuring Data Integrity with SHA-256  
9. Tool 6 — Infrastructure as Code Security Analysis  
10. Shared security architecture  
11. Runtime, installation, launcher and uninstallation  
12. Testing and validation record  
13. Release engineering and reproducibility  
14. Branding, interface, copyright and license  
15. Safe operating guidance and known limitations  
16. Roadmap and long-term vision  
17. Operator quick reference  
18. Appendix — recorded V1.3 milestones and evidence

---

# 1. Project overview and purpose

HOF DST means **Hash Over Flow — Developer Security Toolkit**. It is a terminal-first toolkit for defensive developer security and engineering hygiene. The V1.3 application brings six practical inspection and integrity capabilities together behind one consistent menu.

The design emphasizes:

- **Local-first operation:** most checks inspect files, manifests or package metadata on the operator's own machine or selected project directory.
- **Read-only analysis where applicable:** Repository Hygiene, Dependency Inventory, Workflow Security Audit and IaC analysis are designed to inspect rather than rewrite the target repository or deployment configuration.
- **Separation of responsibility:** package inspection, repository hygiene, dependency inventory, workflow auditing, file integrity and infrastructure configuration analysis are separate tools with separate purposes.
- **Safe input and output handling:** untrusted paths, package names, manifest content and terminal output are treated as security boundaries.
- **Explainable results:** findings should identify the file or package context, explain the concern and provide remediation guidance where the tool supports it.
- **Repeatability:** stable output, test fixtures, manifests and checksum verification make results easier to compare and release artifacts easier to validate.

HOF DST is a developer security utility suite. It is not a vulnerability-management platform, endpoint detection system, live cloud posture manager, package manager, malware scanner or certification product. Its analysis is bounded by the rules and input types each tool actually implements.

## 1.1 Six primary tools

| Menu | Exact name | Primary responsibility |
|---|---|---|
| `[1]` | **HoFPI — Package Inspector** | Inspect package information across seven package ecosystems. |
| `[2]` | **Repository Hygiene** | Identify configured secret-like or hygiene risks in a selected repository. |
| `[3]` | **Dependency Inventory** | Inventory supported Python and Node.js declarations and supported npm lockfile entries. |
| `[4]` | **Workflow Security Audit** | Perform read-only heuristic analysis of GitHub Actions workflow YAML. |
| `[5]` | **Ensuring Data Integrity — SHA-256** | Calculate file hashes and verify expected hashes or checksum manifests. |
| `[6]` | **Infrastructure as Code (IaC) Security Analysis** | Inspect Docker, Podman and Kubernetes configuration files for risky settings. |

The remaining menu entries are `[7] Help and Information`, `[8] Star us on GitHub`, and `[0] Exit`.

## 1.2 Product philosophy

The project aims to make defensive checks available in one understandable workflow without hiding the limits of those checks. A report is evidence to investigate, not an automatic verdict on the security of an entire application, repository, machine or cluster.

A clean result should be understood as: **no configured rule matched within the supported files and analysis scope, and no scan warning was raised**—not as a guarantee that all risks have been found or eliminated.

---

# 2. Project evolution and engineering decisions

The project evolved from focused developer-security utilities into an integrated terminal application. The V1.3 work concentrated on consolidating the menu, strengthening input/output boundaries, adding deeper infrastructure analysis, making installation reproducible and retaining proof of the test and release process.

## 2.1 Engineering direction

The product combines a Bash terminal interface with Python analysis modules. Bash handles navigation, interactive prompts and calls into the Python utilities. Python provides structured file discovery, parsing, validation, rule evaluation and machine-readable results where implemented.

This separation keeps menu concerns distinct from analysis logic and allows individual Python tools to be tested independently of the interactive shell.

## 2.2 Important decisions

- The application retains the six-tool menu and its approved names. The menu is not to be casually redesigned as part of documentation work.
- The gold master logo remains the primary visual identity. PNG branding assets are retained in the Git repository; package optimization may exclude historical logo variants that are not needed by the installed application.
- The terminal interface may relaunch in Kitty with `--config NONE` when Kitty is available. The menu also has a text fallback.
- The V1.3 installer creates a per-application runtime rather than requiring the operator to install project dependencies into the system Python environment.
- The release builder exports committed source, rejects a dirty working tree (including untracked files), writes release metadata and a file manifest, creates the archive and verifies its checksum.
- Historical backups and recovery material are kept outside the Git repository under `~/Projects/HOF-DST-backups`; they are not treated as disposable repository clutter.
- Other projects under `~/Projects/` are separate and are not part of HOF DST.
- No push or external publication is inferred from local commits or release archive generation. Publication requires its own explicit approval.

## 2.3 Recorded V1.3 development milestones

The available project record includes these local commits:

| Commit | Recorded message | Significance |
|---|---|---|
| `2dcbfc5` | `feat: add IaC security analysis and harden toolkit` | Added the infrastructure security analysis and associated hardening work. |
| `046bc66` | `fix: provision isolated runtime and add project dedication` | Added application-local runtime provisioning and the dedication. |
| `648a0e9` | `docs: add HOF DST V1.3 interface screenshot` | Added the supplied main-menu screenshot to the project README. |
| `8c62a7f` | `build: add reproducible V1.3 release builder` | Added the reproducible V1.3 release build script and metadata validation in installer tests. |

The final recorded builder commit was `8c62a7fa2402e8b8200acb172e5dca9d0724b47e`. The builder was subsequently run against that committed state and produced the optimized V1.3 archive.

---

# 3. Product menu and operating model

The menu is implemented in `cli/hof-dst-menu.sh`. It calculates its project root relative to the script path, sources shared input-validation and terminal-output libraries, sources the container-audit adapter, chooses the Python executable, selects logo variants and defines the interactive entry points.

## 3.1 Menu dispatch

| Choice | Function or action visible in the menu source |
|---|---|
| `[1]` | `package_inspector` |
| `[2]` | Calls `tools/repo_hygiene.py` with the selected repository path. |
| `[3]` | Calls `tools/dependency_inventory.py` with the selected repository path. |
| `[4]` | Calls `tools/workflow_audit.py` with the selected repository path. |
| `[5]` | `data_integrity` |
| `[6]` | Calls `hof_dst_container_audit_menu` from `cli/container_audit.sh`. |
| `[7]` | `show_information` |
| `[8]` | `open_github` |
| `[0]` | Displays the closing screen and exits. |

The repository-scanning options prompt for a repository directory, defaulting to the HOF DST project root. They expand a leading `~`, resolve relative paths against the project root, reject a non-directory target and canonicalize the selected path before invoking the tool. The wrapper displays the tool's exit code and returns to the menu.

## 3.2 Terminal presentation

The menu:

- Clears the terminal when attached to an interactive terminal.
- Displays the master PNG using Kitty's `kitten icat` integration when running in Kitty and the image is available.
- Uses ANSI logo assets and a centered text fallback when the image integration is not active.
- Enables true-colour formatting only for a suitable interactive terminal and respects `NO_COLOR` and `TERM=dumb`.
- Uses `tput cols` with an 80-column fallback for centering.
- Provides an explicit close screen identifying Hash Over Flow and B3Nz4R1-DevSecOps.

## 3.3 Help and GitHub integration

`[7] Help and Information` displays the project name, approved UI security statement, protection scope, IaC analysis summary, copyright, platform/runtime information and source repository URL.

`[8] Star us on GitHub` prints the repository URL and attempts to open it using `xdg-open` on Linux or `open` on macOS. If neither helper exists, it leaves the URL visible for manual navigation.

---

# 4. Tool 1 — HoFPI: Package Inspector

**Menu label:** `[1] HoFPI — Package Inspector`  
**Purpose:** provide a unified interactive entry point for inspecting packages using the package ecosystem's own metadata tools.  
**Implementation location:** `package_inspector()` in `cli/hof-dst-menu.sh`.

HoFPI is not one generic package scanner. It presents seven ecosystem choices and uses the relevant system command for each. The operator supplies a package name; HOF DST validates the identifier for that ecosystem before invoking the command through the terminal-output sanitization helper.

## 4.1 Supported ecosystems and inspection behavior

| HoFPI option | Ecosystem | Commands and information displayed |
|---|---|---|
| `[1]` | Debian/Linux — dpkg and APT | `dpkg-query -W` for installed package name, status and version; `apt-cache policy` for package candidate/repository policy where available. |
| `[2]` | Red Hat/Fedora — DNF and RPM | `rpm -qi` for installed package details; `rpm -qR` for requirements; `dnf repoquery --info --installed` and `dnf info` for installed/repository metadata where available. |
| `[3]` | Arch Linux — pacman | `pacman -Qi` for installed package information and `pacman -Si` for repository information. |
| `[4]` | Alpine Linux — APK | `apk info -a`, `apk info -R` and `apk policy` for package details, dependencies and policy. |
| `[5]` | macOS/Linux — Homebrew | `brew info`, `brew deps` and `brew uses --installed` for formula/cask details, dependencies and installed dependents. |
| `[6]` | Python — pip | `python3 -m pip show` for package metadata in the Python environment used by that command. |
| `[7]` | JavaScript — npm | `npm view` for registry version, description and license metadata; `npm ls -g` for global installation; and, when the HOF DST project has a `package.json`, `npm ls --prefix` for project installation. |

The command availability checks are explicit: if an ecosystem utility is unavailable, HoFPI reports that rather than silently pretending an inspection was performed.

## 4.2 Safe invocation model

The menu calls `hofdst_validate_package_name` with the ecosystem identifier and the user-supplied package name. Invalid identifiers are rejected before a package command is run. The supported metadata commands are passed to `hofdst_run_sanitized`, rather than interpolating the package name into a shell command string.

This reduces shell-injection exposure and keeps command output inside the terminal sanitization boundary. The specific command options remain those of the native ecosystem package tools.

## 4.3 What HoFPI does and does not do

HoFPI is designed for inspection, not package lifecycle management. The visible implementation queries package information, dependency metadata and installed state; it does not issue install, upgrade or remove commands.

Some queries may consult configured repositories or a registry. For example, `apt-cache policy`, DNF repository information, Homebrew metadata and `npm view` can depend on the host's configured package sources and network connectivity. The tool should therefore not be described as universally offline.

It is not a vulnerability scanner, malware detector, signature-verification engine or complete software inventory of the entire host. The result is the metadata returned by the native package manager/registry command.

## 4.4 Example workflow

1. Open HOF DST and select `[1]`.
2. Select the ecosystem corresponding to the target package.
3. Enter a package name in that ecosystem's accepted format.
4. HOF DST validates the identifier.
5. The relevant package metadata commands run if available.
6. Review the output and press Enter to return to the HoFPI submenu.
7. Select `[0]` to return to the main menu.

---

# 5. Tool 2 — Repository Hygiene

**Menu label:** `[2] Repository Hygiene`  
**Purpose:** help detect configured repository hygiene risks, including common secret-like material, before code is shared or committed.  
**Implementation entry point:** `tools/repo_hygiene.py`.

The menu requests a repository path, defaults to the HOF DST root, resolves the path and invokes the Python scanner. The scanner is intended as a local, read-only heuristic check. It reports the location and rule context of potential matches rather than exposing matched secret values.

## 5.1 Intended use

Repository Hygiene is useful as an early review step for a working tree or source directory. It can help identify suspicious credential-like values and patterns that deserve manual examination before publication. It is deliberately positioned as a hygiene aid, not as a guarantee that a repository contains no secrets.

The previously documented scanner interface supports the following direct use:

```bash
python3 tools/repo_hygiene.py .
python3 -m unittest discover -s tools/tests -v
```

The documented exit behavior is:

| Exit code | Meaning |
|---:|---|
| `0` | No configured secret-like patterns detected. |
| `1` | Potential findings need review. |

Invalid input paths are rejected by the command-line parser.

## 5.2 Safe reporting

The documented scanner reports file paths, line numbers and rule names; it does not print matched values. This is important because a security scanner should not create a second disclosure by echoing a credential into terminal output or logs.

## 5.3 Limitations

The heuristic scan must not be mistaken for a comprehensive secret-scanning service. The documented scope does not include:

- Complete Git history analysis.
- Binary file inspection.
- Scanning the contents of archives.
- Every ignored-file or generated-file scenario.
- Every possible credential format or encoding.
- Validation that a possible credential is active or exploitable.

False positives and false negatives are possible. Every finding should be reviewed, and high-risk credentials should be rotated/revoked through the relevant provider if exposure is confirmed. A clean scan does not prove that secrets are absent from repository history, external artifacts or unscanned files.

---

# 6. Tool 3 — Dependency Inventory and software supply-chain visibility

**Menu label:** `[3] Dependency Inventory`  
**Implementation:** `tools/dependency_inventory.py`  
**Purpose:** read supported Python and Node.js dependency manifests and produce a deterministic structured inventory.

The supplied implementation is a read-only parser. It uses Python's standard library for manifest parsing and the shared `safe_fs` helpers for bounded file reading. It does not install dependencies or make network requests.

## 6.1 Supported input sources

### Python

- `requirements*.txt` files.
- PEP 621 `[project]` `dependencies` declarations in `pyproject.toml`.
- PEP 621 `[project.optional-dependencies]` groups.
- Package name, version requirement, environment marker, source file and group are recorded.
- Continuation lines ending with a backslash are joined before parsing.

The parser ignores blank lines and comments. It does not follow `-r` / `--requirement` includes, editable directives or local/VCS/URL declarations; unsupported include/editable forms are reported as warnings where recognized.

### Node.js

- `package.json` fields: `dependencies`, `devDependencies`, `optionalDependencies` and `peerDependencies`.
- `package-lock.json` package entries for `lockfileVersion` 2 and 3.
- Lockfile path parsing supports scoped package names and nested `node_modules` paths.
- Locked package versions and groups such as `dev`, `optional`, and `devOptional` are captured separately from declared packages.

Package-lock entries are validated. The lockfile version must be a genuine JSON integer (not a Boolean, float or numeric string) and must be 2 or 3. Malformed package paths, invalid metadata, missing/blank versions and unsupported structures are skipped with warnings. Workspace/link entries are reported rather than silently resolved. Alias declarations remain visible as declarations; a lockfile package-name mismatch is identified as a possible npm alias.

## 6.2 Inventory data model

Each dependency record contains:

- `name` — package name.
- `requirement` — declared constraint or locked version.
- `marker` — Python environment marker, where present.
- `source` — relative manifest path.
- `group` — requirements/project dependency group or npm dependency group.
- `ecosystem` — `python` or `node`.

The inventory object contains `dependencies`, `locked_dependencies`, `warnings` and `optional_tools`.

The optional tool detector reports whether `kitty` and `kitten` are present on `PATH`, their executable paths and their documented terminal-integration purpose. This check only detects command availability; it does not test versions, configuration or functionality.

## 6.3 Output modes

Text output is the default. JSON output is enabled with:

```bash
python3 tools/dependency_inventory.py . --format json
```

JSON preserves the dependency records, locked npm entries, warnings, optional integration tool data and limitation statements. This makes the output useful as structured input for downstream supply-chain reporting.

The interactive menu calls the default text mode:

```bash
python3 tools/dependency_inventory.py <repository-path>
```

The scan excludes `.git`, `.venv`, `venv`, `node_modules`, `__pycache__`, `.pytest_cache`, `dist` and `build` directories. Candidate files are sorted, and records are sorted deterministically by ecosystem, source, group, name, requirement and marker.

## 6.4 Node dependency hardening work

The Node dependency inventory received a dedicated hardening patch and regression tests. The recorded patch work covers:

- Strict npm lockfile version type checking and support limited to versions 2 and 3.
- Validation of nested/scoped package paths, including rejection of empty, dot and traversal path segments.
- Validation of package-name metadata and version values.
- Warning generation for npm aliases whose manifest and lockfile identities differ.
- Explicit reporting for workspace/link package entries rather than claiming they were resolved.
- Regression cases for unsupported lockfile versions, malformed paths/metadata, aliases and workspace links.
- Updates to the tool README and dependency supply-chain lab notes.

The test source includes cases for Python requirements constraints and markers, `pyproject.toml` base and optional groups, malformed TOML structures, ignored virtual environments, Node dependency groups, npm lockfile v2/v3, scoped and nested packages, malformed JSON, metadata validation and workspace/alias behavior.

## 6.5 SBOM and supply-chain boundary

Dependency visibility is an important input to software supply-chain work. The JSON inventory provides names, versions/constraints, source manifests, dependency groups and warnings. It can support a later SBOM pipeline or be combined with other evidence.

However, the implementation supplied for `tools/dependency_inventory.py` contains an explicit limitation statement: it **does not generate a complete Software Bill of Materials (SBOM)**. It also explicitly says it is not a vulnerability scan, does not resolve Python transitive dependencies, does not query a vulnerability database or registry, and does not inspect the installed environment.

For accuracy, this manual documents the current feature as **Dependency Inventory and npm lockfile analysis**, with structured JSON useful for supply-chain reporting. It does not claim CycloneDX or SPDX generation unless a separate exporter is present and independently reviewed. This preserves a trustworthy product description while keeping the SBOM direction visible as an integration/extension area.

---

# 7. Tool 4 — Workflow Security Audit

**Menu label:** `[4] Workflow Security Audit`  
**Implementation:** `tools/workflow_audit.py`  
**Tests:** `tools/tests/test_workflow_audit.py`  
**Purpose:** perform read-only heuristic inspection of GitHub Actions workflow files under `.github/workflows`.

The recorded implementation contains a `Finding` data model with path, line number, rule ID, severity, message and remediation. It discovers `.yml` and `.yaml` files and returns findings in stable line/rule order. The inspected source imposes a 1 MiB per-file size limit and decodes workflow files as UTF-8.

## 7.1 Audit checks

The source-backed rule set includes:

| Rule | Severity | Concern |
|---|---|---|
| `WFA000` | MEDIUM | Workflow file could not be inspected, for example due to size, encoding or filesystem error. |
| `WFA001` | HIGH | Workflow or job uses `write-all` token permissions. |
| `WFA002` | HIGH or MEDIUM | Permission scope grants write access; high-impact scopes receive HIGH severity. |
| `WFA003` | HIGH | Workflow declares the `pull_request_target` trigger. |
| `WFA004` | HIGH | Untrusted GitHub event/ref data is interpolated directly into shell script source. |
| `WFA005` | MEDIUM | Action reference is not pinned to a full commit SHA, or Docker action image is not digest-pinned. |
| `WFA006` | MEDIUM | `actions/checkout` does not explicitly disable persistent credentials. |
| `WFA007` | MEDIUM | No explicit workflow-level permissions block is present. |
| `WFA008` | MEDIUM | An action reference has no version/reference after `@`. |
| `WFA009` | MEDIUM | A GitHub secret is directly interpolated into a shell script. |

The auditor removes ordinary YAML comments outside simple quoted strings before applying the checks. It tracks indentation for top-level permissions and trigger sections, job-level permission mappings and `run:` block content. It attempts to avoid treating sibling YAML keys as shell-script content. Findings are deduplicated and sorted to support repeatable output.

## 7.2 Example risk patterns and remediation direction

- Replace broad `write-all` permissions with minimum required scopes.
- Avoid running untrusted pull-request code in privileged `pull_request_target` contexts.
- Pin third-party actions to reviewed full 40-character commit SHAs; pin container-based actions to immutable image digests.
- Set `persist-credentials: false` for checkout unless later authenticated Git operations are required.
- Do not embed attacker-controlled GitHub event/ref expressions directly inside shell source. Pass data through environment variables and quote their use.
- Avoid direct secret interpolation in shell script text; use environment variables and carefully quote access.

## 7.3 Output and approved clean-result language

The approved clean-result presentation is:

**WORKFLOW SECURITY AUDIT**  
**PASS**  
**No configured security risk patterns detected.**

The assessment-method line should remain separate and concise: **Static heuristic analysis.**

This wording is intentionally bounded. PASS means that the configured static patterns were not detected in the scanned workflow files; it is not a proof that the workflow is safe, that every GitHub Actions risk has been detected, or that the workflow has been executed or penetration-tested.

## 7.4 Test and CI engineering

The recorded workflow source includes tests for missing permissions, broad write permissions, comments that should not trigger findings, `pull_request_target`, SHA-pinned and tag-based action references, multi-line action definitions, checkout credential settings, shell interpolation and parser edge cases.

A recorded GitHub Actions quality workflow change expanded the Python test matrix to Python 3.11, 3.12 and 3.13, disabled checkout credential persistence and pinned `actions/checkout` and `actions/setup-python` to full commit SHAs. It runs unit tests and compiles Python sources.

The scanner is read-only and heuristic. It does not execute workflows, contact GitHub, validate remote action provenance, evaluate every YAML semantic edge case or prove the effective permissions/contexts at runtime.

---

# 8. Tool 5 — Ensuring Data Integrity: SHA-256

**Menu label:** `[5] Ensuring Data Integrity — SHA-256`  
**Implementation:** `data_integrity()` in `cli/hof-dst-menu.sh`  
**Primary utility:** `sha256sum` on the supported Linux release path.

This menu item provides three separate operations for file integrity workflows.

## 8.1 Calculate a file checksum

The operator enters a file path. A leading `~` is expanded to the user's home directory. The menu checks that the target is a readable regular file and invokes:

```bash
sha256sum -- "$file"
```

The sanitized output helper handles the command output. Failure to calculate the checksum is reported with the command exit code.

## 8.2 Verify against an expected SHA-256 value

The operator supplies a file path and expected digest. HOF DST validates that the expected value is exactly 64 hexadecimal characters, calculates a digest from the file stream, validates that the calculated output can be parsed as a 64-character hexadecimal value, and compares the values case-insensitively.

The menu reports either:

- `INTEGRITY VERIFIED — MATCH`, with the calculated digest; or
- `INTEGRITY FAILURE — MISMATCH`, with the calculated digest.

A missing/unreadable file, invalid expected digest or read/hash error is reported separately.

## 8.3 Verify a checksum manifest

The operator supplies a checksum manifest path. HOF DST runs:

```bash
sha256sum --check --strict -- "$manifest"
```

A successful check produces `MANIFEST VERIFICATION PASSED`; failure produces `MANIFEST VERIFICATION FAILED` and includes the exit code.

The `--strict` option makes malformed checksum lines relevant to the verification result rather than silently accepting them.

## 8.4 Appropriate use cases

- Verify a downloaded release archive against its published sidecar checksum.
- Re-check a backup or transferred file against a previously recorded digest.
- Validate a set of files using a checksum manifest.
- Record a stable content digest during internal evidence handling.

A checksum only verifies correspondence with the expected digest supplied. It does not establish who produced the file or whether the expected checksum itself came from a trusted source. For release authenticity, distribute the checksum through a trusted channel and consider signed release metadata in future release engineering.

The current interactive function depends on `sha256sum`. It reports that utility as unavailable rather than claiming a check was performed. The V1.3 installer is Linux x86_64-only; although the menu describes the interface as Linux/macOS, the SHA-256 implementation and packaging support should be checked before claiming identical behavior on every macOS environment.

---

# 9. Tool 6 — Infrastructure as Code (IaC) Security Analysis

**Menu label:** `[6] Infrastructure as Code (IaC) Security Analysis`  
**Core implementation:** `tools/container_audit.py`  
**Menu adapter:** `cli/container_audit.sh`  
**Documentation:** `docs/container-kubernetes-security-audit.md`  
**Purpose:** local, read-only static analysis of Docker, Podman and Kubernetes configuration files before images are built or workloads are deployed.

The scanner was added as a substantial V1.3 feature. The interface name was updated to the approved menu wording, **Infrastructure as Code (IaC) Security Analysis**, while the underlying engine is a container and orchestration configuration auditor.

## 9.1 Supported file types and ecosystems

| Platform | Supported inputs |
|---|---|
| Docker | Dockerfiles and Docker Compose YAML. |
| Podman | Containerfiles, Podman Compose YAML, and Quadlet `.container` / `.pod` unit files. |
| Kubernetes | YAML resources, including workload/Pod specifications, RBAC Roles/bindings and Secret manifests. |

The command-line tool supports `--platform all`, `--platform docker`, `--platform podman` and `--platform kubernetes`. It accepts a project directory or supported file and can emit JSON using `--format json`.

Examples:

```bash
python3 tools/container_audit.py .
python3 tools/container_audit.py ./deploy
python3 tools/container_audit.py ./Dockerfile
python3 tools/container_audit.py . --format json
python3 tools/container_audit.py . --platform kubernetes
```

PyYAML 6.x is required for Compose and Kubernetes YAML analysis. Dockerfile/Containerfile and Quadlet-only inspection can run without PyYAML; YAML files are reported as not analyzed if that dependency is missing.

## 9.2 Docker analysis

The documented rule coverage includes:

- Base images without an explicit tag or using `:latest`; non-latest tags are not treated as immutable, so digest pinning is recommended.
- Final image stages without a declared non-root `USER` and explicit root-user configuration.
- Literal secret-like values in Dockerfile `ARG` and `ENV` instructions.
- Remote URLs used with `ADD`.
- Compose privileged mode, writable root filesystems, host network/PID/IPC namespace use, dangerous capabilities, sensitive host mounts, engine sockets, host devices, weakened security options, root users and literal secret-like environment/build arguments.

## 9.3 Podman analysis

Podman checks include the shared Containerfile/Compose checks where applicable and specific Quadlet handling:

- `.container` analysis is limited to the `[Container]` section; `.pod` analysis is limited to `[Pod]`.
- Systemd `[Service]` keys are not misclassified as container properties.
- Image references, root user configuration, `UserNS=host` and explicit empty `UserNS=` values, and `Network=host` are inspected.
- Capabilities, device passthrough, disabled security labels, unconfined seccomp, `NoNewPrivileges=false`, writable root settings and `Unmask=ALL` are covered.
- Podman arguments that request privileged execution, host namespaces, dangerous capabilities, device passthrough, disabled confinement or engine-socket exposure are reviewed.
- Sensitive bind mounts and literal secret-like Quadlet environment values are included.

The tool does not claim to determine whether Podman is actually running rootless. It reports explicit configuration evidence that may weaken namespace isolation; runtime state remains outside scope.

## 9.4 Kubernetes analysis

The documented Kubernetes checks cover:

- Privileged containers, privilege escalation, root execution, writable root filesystems and dangerous Linux capabilities.
- Unconfined seccomp/AppArmor settings and unmasked proc.
- Host network/PID/IPC namespace use and `hostPath` volumes.
- Images without explicit tags or using `:latest`.
- Service-account token auto-mounting.
- RBAC wildcard permissions, privilege-escalation verbs, access to Kubernetes Secrets, `cluster-admin` bindings and anonymous/unauthenticated subjects.
- Embedded Kubernetes Secret values and literal secret-like environment values.
- Missing explicit container security context as a low-severity hardening recommendation when no Pod-level context exists.

The implementation includes stable rule identifiers, with representative identifiers visible in the source such as `K8S-PRIV-001`, `K8S-RBAC-001` through `K8S-RBAC-005`, `K8S-SECRET-001`, `K8S-SECRET-002`, `K8S-HOSTPATH-001`, `K8S-IMG-001`, `K8S-USER-002`, `K8S-ROOTFS-001`, `K8S-CAP-001` and `K8S-SECCOMP-001`.

Kubernetes list aliases and recursive/deep structures are bounded. Repeated/cyclic aliases or excessive nesting are skipped with a warning rather than allowing unbounded recursion. Malformed object shapes are reported as incompletely analyzed.

## 9.5 Finding format and exit behavior

Findings carry a stable rule identifier, platform, severity, relative file path, line reference, explanation and remediation guidance. Severity levels include `CRITICAL`, `HIGH`, `MEDIUM`, `LOW` and `INFO`.

| Exit code | Meaning |
|---:|---|
| `0` | No configured findings and no scan warnings. |
| `1` | One or more findings require review. |
| `2` | Scan incomplete or invalid input; inspect warnings/errors. |

A warning returns exit code 2 so malformed or unreadable input cannot be mistaken for a clean scan. Secret-like values are redacted; reports identify the relevant key/variable context without printing the value.

## 9.6 Safety and boundaries

The scanner is read-only static configuration analysis. It does not:

- Execute containers or call Docker/Podman daemons.
- Contact image registries or inspect image contents/installed packages.
- Inspect running containers, runtime events, daemon configuration or host state.
- Authenticate to Kubernetes or query a live API server/cluster.
- Evaluate admission controllers or the full deployed cluster state.
- Render Helm charts or inspect all Helm template behavior.
- Follow external secret providers or Compose `env_file` content.
- Resolve every inheritance, substitution, YAML anchor, override or runtime interaction that affects effective configuration.

The documented input constraints include supported file types only, a maximum supported file size of 2 MiB, non-regular-file and symlink handling, skipped/cache directories and bounded Kubernetes alias recursion. YAML parsing uses PyYAML's safe loader. Malformed YAML and duplicate mapping keys are warnings, because silently choosing one duplicate value could hide a configuration setting.

Manifest-derived control characters and bidi controls are escaped before terminal display. The scanner does not run subprocesses, make network calls, install packages or change the source files.

## 9.7 Recorded validation example

During V1.3 integration testing, a deliberately vulnerable fixture was created with one Kubernetes manifest, one Podman Quadlet and one Dockerfile. The menu's option `[6]` scanned three files and reported ten findings:

| Severity | Count |
|---|---:|
| CRITICAL | 1 |
| HIGH | 5 |
| MEDIUM | 4 |
| **Total** | **10** |

The critical example was `K8S-PRIV-001`. High-severity examples included `K8S-HOSTNET-001`, `K8S-USER-002`, `POD-USER-001`, `POD-HOST-001` and `POD-CAP-001`. Medium examples included unpinned image and user configuration findings.

These were intentional test-fixture findings, not evidence that the operator's real host or Kubernetes cluster contained those issues.

---

# 10. Shared security architecture

HOF DST's security posture is not one control. It is a collection of boundaries across the shell interface, filesystem access, tool inputs, parser behavior, report output and installation workflow.

## 10.1 Input validation

The main menu sources `cli/lib/input_validation.sh`. The supplied installer checks confirm that this library is a required V1.3 security component. HoFPI calls ecosystem-aware package-name validators before executing package-inspection commands. The menu resolves project paths before calling repository scanners.

The approved UI protection scope is:

- Command injection.
- Unsafe shell execution.
- Untrusted input handling.
- Terminal escape injection.

The UI's approved security statement is: **UI Security: Hardened by HOF DST**. This describes the intended protection scope and must not be promoted as a formal security certification or a guarantee that every possible injection issue has been eliminated.

## 10.2 Sanitized command output

The menu sources `cli/lib/terminal_output.sh` and `cli/lib/sanitize_terminal_output.py`. External package-manager output and user-controlled package metadata can contain terminal control sequences or unexpected text. HOF DST routes relevant command output through `hofdst_run_sanitized` so unsafe terminal sequences are neutralized before display.

The IaC scanner separately escapes control and bidi characters derived from manifest data. This prevents resource names or values from being used to inject terminal control behavior or visually reorder output.

## 10.3 Filesystem safety

`tools/safe_fs.py` is a required runtime component. The dependency inventory imports `iter_regular_files` and `read_text_beneath` from this module. This gives the inventory a shared mechanism for file discovery and reading beneath the selected project root, rather than treating every discovered path as automatically safe.

The container-audit implementation also documents skipping symlinks and non-regular files, use of no-follow semantics where the platform supports it, and warnings when skipped paths affect scan coverage.

## 10.4 Parser and resource boundaries

The dependency inventory validates JSON/TOML structures and npm lockfile paths. The workflow auditor enforces a maximum workflow file size and catches decoding/reading errors. The IaC scanner uses safe YAML loading, bounds recursion for Kubernetes List aliases, and reports malformed structures instead of claiming full analysis.

These limits are security and reliability controls, but they also mean some files may be skipped or partially analyzed. Warnings are part of the result and must be read before interpreting a scan as clean.

## 10.5 Read-only behavior

The repository, dependency, workflow and IaC analysis tools are intended to inspect the chosen targets without modifying them. HoFPI retrieves metadata; the SHA-256 utility reads files to hash them. Installation/uninstallation are the deliberately mutating lifecycle operations and have their own guarded procedures.

---

# 11. Runtime, installation, launcher and uninstallation

## 11.1 Runtime requirements

The Help and Information screen requires Python 3.11 or newer. The recorded release metadata specifies:

- Target: Linux x86_64.
- Python 3.11 or newer.
- PyYAML `>=6.0.4,<7` for the packaged runtime.

The dependency inventory uses Python standard-library parsing. PyYAML is needed by YAML-based container/Compose/Kubernetes analysis. The packaged V1.3 runtime is isolated inside the application directory.

## 11.2 Installer checks

The installer at `packaging/v1.3/install.sh` requires a normal, non-root user, Linux and x86_64 architecture. It verifies required commands and files before proceeding. The recorded source checks for the master branding asset, menu, README, license, ANSI logo, uninstaller, safe filesystem module, input-validation library, terminal-output library and sanitizer.

The installer checks that the HoFPI function and SHA-256 module exist and that all seven package ecosystem labels are present. It runs `bash -n` against the menu.

It rejects symlinked installation locations and validates ownership/permissions for the home directory, `.local`, launcher directory, XDG data home and application parent. It stages the application, checks that staged symlinks do not escape the installation tree, validates required source components and writes a managed-install marker.

The installer generates launchers:

- `~/.local/bin/hofdst-v1.3`
- `~/.local/bin/uninstall-hofdst-v1.3`

The application is installed at:

- `~/.local/share/hof-dst/V1.3` (with the usual XDG data-home behavior when configured).

The managed launcher supports `--self-test` and can relaunch in Kitty where available. The application-local runtime avoids relying on an unrelated global Python environment.

## 11.3 Installation and self-test commands

From the extracted V1.3 release directory:

```bash
bash packaging/v1.3/install.sh
~/.local/bin/hofdst-v1.3 --self-test
~/.local/bin/hofdst-v1.3
```

The recorded successful launcher output is:

```text
HOF-DST V1.3 launcher OK
```

## 11.4 Uninstallation

Run:

```bash
~/.local/bin/uninstall-hofdst-v1.3
```

The uninstaller is designed to verify its managed-install marker and ownership context before removing the managed application. Recorded isolated testing confirmed that the HOF DST development project and `hofdst` shortcut were preserved, and prior installation backups were retained.

Do not manually remove installation data until the uninstaller's target and backup behavior have been reviewed. The project backups under `~/Projects/HOF-DST-backups` are separate from the managed application installation.

## 11.5 Replacement and rollback harness

A temporary V1.3 replacement/rollback test harness injected one controlled `mv` failure during a replacement path. The recorded result was restoration of the original application and launchers and no orphaned backup directory.

This is a focused fault-injection test, not proof of recovery from every possible interruption, power loss, filesystem error, disk-full condition or failure timing. The harness is test infrastructure, not a shipped toolkit feature.

---

# 12. Testing and validation record

The following results were recorded during V1.3 engineering. They should be read as historical test evidence supplied during development, not as tests freshly rerun by the documentation author.

| Area | Recorded result | Interpretation |
|---|---|---|
| Full Python project suite | **127 passed; 14 subtests passed** | Full suite result recorded during V1.3 validation. |
| Container/IaC regression tests | **43 tests passed** | Regression evidence for the container/IaC analyzer. |
| Installer runtime | PyYAML 6.0.4 provisioned | Application-local runtime dependency was installed and import-checked. |
| Launcher | `HOF-DST V1.3 launcher OK` | Managed launcher self-test passed in isolated installation testing. |
| Isolated installer integration | PASS | Staging, install, test run and uninstaller flow were exercised in a disposable test home. |
| Installer's embedded project tests | **127 passed; 14 subtests passed** | Installer test flow executed the project test suite. |
| Uninstaller preservation | PASS | Development project, shortcut and previous-install backups were preserved. |
| IaC integration fixture | 3 files scanned; 10 intentional findings | Menu-to-scanner flow verified on Dockerfile, Podman and Kubernetes test fixture. |
| Release checksum | `sha256sum -c` returned OK | Sidecar matched the rebuilt archive. |
| Release manifest | All listed files verified | Internal `MANIFEST.sha256` checks passed in the extracted archive. |
| Tar integrity | Archive listing/extraction succeeded | Compressed archive structure was readable. |
| Git working tree | Clean after final build | No pending tracked or untracked files were reported at the recorded checkpoint. |

## 12.1 IaC regression and bundle evidence

A separate container-audit bundle validation record shows an isolated bundle workspace and disposable test repository. It records 30 focused container tests passing, Python compilation passing, Bash syntax checks passing, an isolated installer simulation passing, and the existing main-menu file remaining unchanged during that isolated simulation. That record explicitly says it was not run inside the user's actual V1.3 repository and does not establish menu integration by itself. The later V1.3 menu-to-scanner test fixture and 43-test regression result provide separate integration/regression evidence.

## 12.2 Evidence caveat for the final isolated archive run

The user reported completing the final isolated test command after extracting the rebuilt archive, verifying `MANIFEST.sha256` and running `packaging/v1.3/test-install.sh`. The complete console output of that last run was not retained in the documentation context. Earlier isolated installer test output explicitly showed release metadata verification, 127 project tests plus 14 subtests, launcher self-test and uninstallation passing. This manual therefore records the previous explicit pass evidence and notes the missing final-run transcript instead of claiming to have independently observed it.

## 12.3 What the tests do not prove

Passing tests establish behavior for the test cases exercised. They do not prove that every user input, parser edge case, operating system, terminal emulator, package repository, GitHub workflow construct or live infrastructure environment has been covered. They are not a penetration test or independent security certification.

---

# 13. Release engineering and reproducibility

## 13.1 Release builder

The reproducible V1.3 release builder is:

```bash
scripts/build-release-v1.3.sh
```

It performs the following sequence:

1. Resolves the Git repository root and verifies required commands.
2. Rejects a dirty working tree, including untracked files.
3. Captures the current commit and branch.
4. Exports committed source using `git archive HEAD`.
5. Removes selected release-only legacy/historical branding variants from the staging tree while retaining the master visual assets needed by the application.
6. Writes `RELEASE-INFO.txt` with version, target, branch, commit, license, copyright, runtime and install/uninstall instructions.
7. Generates `MANIFEST.sha256` for staged files.
8. Creates the compressed release archive.
9. Generates the SHA-256 sidecar and verifies it.
10. Checks tar archive integrity.

## 13.2 Release outputs

Recorded artifact paths:

```text
dist/HOF-DST-v1.3-linux-x86_64.tar.gz
dist/HOF-DST-v1.3-linux-x86_64.tar.gz.sha256
```

The optimized archive produced after commit `8c62a7f` was approximately 2.2 MB. The original approximately 12 MB archive was copied to `~/Projects/HOF-DST-backups/release-before-optimization/` before optimization. The purpose was to preserve the original evidence while excluding unneeded historical branding files from the distributed archive.

## 13.3 Verification commands

```bash
sha256sum -c dist/HOF-DST-v1.3-linux-x86_64.tar.gz.sha256

tar -tzf dist/HOF-DST-v1.3-linux-x86_64.tar.gz

VERIFY_DIR="$(mktemp -d /tmp/hof-dst-v1.3-check.XXXXXX)"
tar -xzf dist/HOF-DST-v1.3-linux-x86_64.tar.gz -C "$VERIFY_DIR"
(
  cd "$VERIFY_DIR"
  sha256sum -c MANIFEST.sha256
  bash packaging/v1.3/test-install.sh
)
RESULT=$?
rm -rf "$VERIFY_DIR"
exit "$RESULT"
```

Run the extracted-archive test in a disposable environment and retain its full console output with the release evidence.

## 13.4 Why the clean-tree guard matters

A build generated from committed source should be identifiable and reproducible. Rejecting any tracked or untracked working-tree changes prevents a developer from accidentally distributing local modifications that are absent from the recorded commit. The release metadata binds the archive to the branch and commit used for the build, while the internal manifest verifies extracted file content and the sidecar verifies the compressed archive bytes.

A checksum proves byte correspondence with the checksum file; it is not a digital signature and does not prove publisher identity by itself.

---

# 14. Branding, interface, copyright and license

## 14.1 Visual identity

The project uses a dedicated terminal identity and ANSI logo variants. The main menu attempts to show `branding/hof-dst-master.png` through Kitty's image protocol when running in Kitty. ANSI logo assets provide terminal-native presentation. The source tree retains PNG assets; historical variants may be omitted from the optimized installed package when not needed for runtime.

The supplied menu screenshot is included in this document as the primary V1.3 interface reference. The approved menu structure and six tool names are preserved.

## 14.2 Approved security and attribution wording

The Help and Information screen displays:

**UI Security: Hardened by HOF DST**

Protection scope:

- Command injection.
- Unsafe shell execution.
- Untrusted input handling.
- Terminal escape injection.

Copyright line:

**Copyright (c) 2026 B3Nz4R1-DevSecOps**

These statements express the project's intended protection and attribution. They do not imply formal certification or prove that every vulnerability class has been eliminated.

## 14.3 Dedication

`DEDICATION.md` expresses the project's purpose and appreciation for developers, security researchers, engineers, educators and open-source community members who believe technology should serve humanity. The dedication is a statement of purpose and appreciation and expressly does not add conditions to the GNU GPL.

## 14.4 License

The project records the license as **GNU GPL-3.0-or-later**. The dedication does not replace, narrow or add conditions to the license. Users and redistributors should read the repository's `LICENSE` file for the complete legal text.

---

# 15. Safe operating guidance and known limitations

## 15.1 Recommended workflow

1. Confirm that the target repository, package or configuration is within your authorization.
2. Start with Repository Hygiene for the selected working tree.
3. Use Dependency Inventory to understand supported manifest declarations and npm lockfile entries.
4. Use Workflow Security Audit against `.github/workflows`.
5. Use IaC Security Analysis against Docker, Podman and Kubernetes configuration files.
6. Use HoFPI when you need focused package metadata for a supported ecosystem.
7. Use SHA-256 to preserve or verify file/release integrity.
8. Review all warnings, skipped files and findings before making changes.
9. Apply remediation deliberately and run the relevant tests again.
10. Preserve the reports and test evidence appropriate to the project.

## 15.2 Operational cautions

- Do not run HOF DST or its installer as root unless a specific tool explicitly requires it; the V1.3 installer intentionally rejects root execution.
- Inspect a package name or file path before relying on the output.
- Do not treat a failed or incomplete scan as a clean scan.
- Treat heuristic matches as leads requiring review.
- Never paste real secrets into documentation, issue reports or test examples.
- Run tests against disposable fixtures where possible.
- Preserve backups outside the Git working tree.
- Keep the release archive, sidecar checksum and internal manifest together.
- Do not assume that a local commit was pushed or publicly released.

## 15.3 Tool-by-tool boundary summary

| Tool | What it provides | Important boundary |
|---|---|---|
| HoFPI | Native package metadata, dependencies and installed-state queries for seven ecosystems. | Not installation/removal, complete host inventory, vulnerability scan or signature verification. Some commands query configured repositories/registries. |
| Repository Hygiene | Heuristic detection of configured secret-like patterns in a selected repository. | Not complete secret scanning; not full Git-history, binary or archive analysis. |
| Dependency Inventory | Supported Python and Node.js declarations plus supported npm lockfile entries; text/JSON. | No complete SBOM export, Python transitive resolution, vulnerability lookup, package installation or environment scan. |
| Workflow Security Audit | Heuristic GitHub Actions YAML rule analysis. | Not execution, full YAML semantics, remote action provenance verification or proof of workflow safety. |
| SHA-256 | File digest calculation, expected digest comparison and strict manifest validation. | Does not authenticate the checksum publisher or establish trust in an untrusted expected digest. |
| IaC Security Analysis | Static Docker, Podman and Kubernetes configuration review. | No image, daemon, runtime, host, live cluster, Helm rendering or effective deployed-state inspection. |

---

# 16. Roadmap and long-term vision

HOF DST's long-term value comes from reliable, composable checks with clear evidence and safe operation. The vision should grow without weakening the principle that every advertised feature must be implemented, documented and tested.

Potential development directions include:

- **SBOM export and interoperability:** if/when an exporter is implemented, add an explicit CycloneDX and/or SPDX generation path, versioned schemas, package identifiers, supplier/purl data where available, validation tests and documented provenance. The current dependency inventory should remain honest about its present limits.
- **Dependency supply-chain enrichment:** optional vulnerability-feed integration, license policy review, provenance/signature checks and transitive resolution, kept separate from the local/offline inventory mode.
- **Broader package ecosystems:** additional manifests and lockfile formats with fixtures, parser boundaries and tests.
- **Repository hygiene expansion:** carefully scoped Git-history scanning and additional secret formats, with safe redaction and archive/binary policy explicitly defined.
- **Workflow audit depth:** richer workflow semantic parsing, reusable workflow relationships, event-context analysis and explainable rule configuration.
- **Data integrity workflows:** optional directory-tree manifests, release verification profiles and trusted-signature support in addition to raw SHA-256 checksums.
- **Infrastructure analysis:** broader IaC ecosystems, policy profiles and optional CI integration while preserving read-only defaults.
- **Reporting:** consistent JSON schemas, stable rule identifiers, report provenance and evidence retention across tools.
- **Cross-platform verification:** automated Linux/macOS tests for the interactive shell and package command adapters; the existing installer remains Linux x86_64-only until other platforms are implemented and validated.

These are roadmap directions, not claims that the capabilities are already in V1.3.

---

# 17. Operator quick reference

## Launch

```bash
~/.local/bin/hofdst-v1.3
```

## Launcher self-test

```bash
~/.local/bin/hofdst-v1.3 --self-test
```

## Uninstall

```bash
~/.local/bin/uninstall-hofdst-v1.3
```

## Direct tool commands

```bash
# Repository Hygiene
python3 tools/repo_hygiene.py .

# Dependency Inventory (text)
python3 tools/dependency_inventory.py .

# Dependency Inventory (JSON)
python3 tools/dependency_inventory.py . --format json

# Workflow Security Audit
python3 tools/workflow_audit.py .

# IaC Security Analysis
python3 tools/container_audit.py .

# IaC JSON report
python3 tools/container_audit.py . --format json

# Focused IaC platform scan
python3 tools/container_audit.py . --platform kubernetes

# Focused test suite examples
python3 -m pytest -q tools/tests/test_container_audit.py
python3 -m unittest discover -s tools/tests -v

# Release build and archive verification
bash scripts/build-release-v1.3.sh
sha256sum -c dist/HOF-DST-v1.3-linux-x86_64.tar.gz.sha256
```

The direct `python3` commands assume execution from the development repository and that its runtime dependencies have been provisioned. For the installed application, use the managed launcher and its application-local runtime.

---

# 18. Appendix — recorded V1.3 milestones and evidence

## 18.1 Core project files referenced in this manual

| Path | Role |
|---|---|
| `cli/hof-dst-menu.sh` | Interactive application menu, HoFPI, SHA-256, navigation and tool dispatch. |
| `cli/lib/input_validation.sh` | Shared input-validation library. |
| `cli/lib/terminal_output.sh` | Terminal-output helper functions. |
| `cli/lib/sanitize_terminal_output.py` | Sanitization of untrusted command output before terminal display. |
| `cli/container_audit.sh` | Menu adapter for IaC analysis. |
| `tools/safe_fs.py` | Shared filesystem discovery/read helpers. |
| `tools/repo_hygiene.py` | Repository hygiene scanner. |
| `tools/dependency_inventory.py` | Python/Node dependency inventory engine. |
| `tools/workflow_audit.py` | GitHub Actions workflow auditor. |
| `tools/container_audit.py` | Docker/Podman/Kubernetes static analyzer. |
| `tools/tests/` | Python test suite for the tools. |
| `docs/container-kubernetes-security-audit.md` | Detailed IaC scanner documentation. |
| `packaging/v1.3/install.sh` | Guarded V1.3 installer. |
| `packaging/v1.3/uninstall.sh` | Managed-install uninstaller. |
| `packaging/v1.3/test-install.sh` | Isolated installation/launcher/uninstallation test. |
| `packaging/v1.3/path_safety.sh` | Installer path/ownership safety helpers. |
| `scripts/build-release-v1.3.sh` | Reproducible release builder. |
| `RELEASE-INFO.txt` | Generated release metadata included in the archive. |
| `MANIFEST.sha256` | Generated file-level release manifest. |
| `DEDICATION.md` | Project dedication and purpose statement. |

## 18.2 IaC integration and regression tests

The dedicated IaC test coverage includes Dockerfile multi-stage behavior, base image pinning, root-user behavior, secret redaction, Compose configuration risks, Podman Quadlet section/property handling, Kubernetes workload security settings, namespaces, host paths, RBAC escalation, Secret handling, source line references, platform filters, malformed YAML/object shapes, recursive/deep List aliases, symlink and non-regular-file handling, skipped directories, JSON output and exit behavior.

## 18.3 Workflow audit rule families

The workflow auditor checks permission breadth, the `pull_request_target` event, action pinning, Docker action digest pinning, checkout credential persistence, untrusted expression interpolation into shell commands and direct secret interpolation. It provides rule IDs, severity, file/line, explanation and remediation rather than modifying the workflow.

## 18.4 Final project statement

HOF DST V1.3 brings six developer-security capabilities into one terminal-first toolkit and reinforces them with shared input, filesystem and terminal-output controls. Its release process uses an isolated runtime, guarded install/uninstall behavior, a reproducible builder, release metadata, an internal manifest and SHA-256 verification. Its engineering record includes unit/regression tests, installer tests, an IaC integration fixture and a focused rollback fault-injection harness.

The project should be presented confidently for what has been built and evidenced, while being equally clear about the boundaries of its heuristics, parsers, supported manifests and runtime coverage. The ambition is large; the claims remain precise.

---

**Copyright (c) 2026 B3Nz4R1-DevSecOps**  
**HOF DST — Hash Over Flow Developer Security Toolkit**  
**GNU GPL-3.0-or-later**
