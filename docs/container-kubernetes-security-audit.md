# HOF DST — Infrastructure as Code (IaC) Security Analysis

## Purpose

The Infrastructure as Code (IaC) Security Analysis is a local, read-only static
configuration analyzer for Docker, Podman, and Kubernetes. It is designed to
identify risky settings in files before images are built or workloads are
deployed.

The initial implementation supports:

- Dockerfiles and Docker Compose YAML.
- Podman Containerfiles, Podman Compose YAML, and Podman Quadlet `.container`
  / `.pod` unit files.
- Kubernetes YAML resources, including Pod/workload specifications, RBAC
  Roles and bindings, and Secret manifests.

The tool does not execute containers, invoke Docker or Podman, contact image
registries, authenticate to Kubernetes, query a cluster, or change files.

## Requirements

- Python 3.10 or newer.
- PyYAML >=6.0.4,<7 for Compose and Kubernetes YAML analysis. Dockerfile,
  Containerfile, and Podman Quadlet-only scans can still run without PyYAML;
  YAML files will be reported as not analyzed when the dependency is absent.

Install the declared tool dependency from the project root:

```bash
python3 -m pip install -r requirements-dev.txt
```

The project dependency addition is:

```text
PyYAML>=6.0,<7
```

## Usage

Scan the current repository:

```bash
python3 tools/container_audit.py .
```

Scan a specific directory or supported file:

```bash
python3 tools/container_audit.py ./deploy
python3 tools/container_audit.py ./Dockerfile
```

Emit machine-readable JSON:

```bash
python3 tools/container_audit.py . --format json
```

Limit the report to one platform:

```bash
python3 tools/container_audit.py . --platform docker
python3 tools/container_audit.py . --platform podman
python3 tools/container_audit.py . --platform kubernetes
```

### Exit codes

| Code | Meaning |
|---:|---|
| `0` | No configured findings and no scan warnings. |
| `1` | One or more findings require review. |
| `2` | Scan incomplete or invalid input; review warnings/errors. |

A warning results in exit code `2` so malformed or unreadable files are not
mistaken for a clean scan.

## Finding format

Each finding reports:

- Stable rule identifier.
- Platform and severity (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, `INFO`).
- Relative file path and line number.
- A concise explanation of the risky configuration.
- A suggested remediation.

Secret-like values are intentionally never included in finding details. The
scanner reports the variable/key name and redacts the value.

## Initial rule coverage

### Docker

- Base images without an explicit tag or using `:latest`; non-latest tags are
  not proven immutable, so digest pinning is recommended.
- Final image stages that do not declare a non-root `USER`.
- Explicit root users.
- Literal secret-like values in `ARG` and `ENV` instructions.
- Remote URLs used with `ADD`.
- Compose services using privileged mode, writable root filesystems,
  host network/PID/IPC namespaces, dangerous capabilities, sensitive host
  mounts, host engine sockets, host devices, weakened security options, root
  users, and literal secret-like environment/build arguments.

### Podman

- Containerfile and Compose checks shared with Docker where applicable.
- `.container` Quadlet files are analyzed only in their `[Container]` section;
  `.pod` files are analyzed only in their `[Pod]` section. Systemd `[Service]`
  properties are not misclassified as container settings.
- Quadlet image references, root-user configuration, `UserNS=host`, explicitly
  empty `UserNS=`, and `Network=host` settings. An empty `UserNS=` value is a
  distinct finding because Podman's documentation defines it as disabling
  user namespaces; `UserNS=host` selects the host user namespace.
- Quadlet `AddCapability`, `AddDevice`, `SecurityLabelDisable`,
  `SeccompProfile=unconfined`, `NoNewPrivileges=false`, `ReadOnly=false`, and
  `Unmask=ALL`.
- Quadlet arguments requesting privileged mode, host namespaces, dangerous
  capabilities, device passthrough, disabled confinement, or engine socket
  exposure.
- Sensitive bind mounts and literal secret-like Quadlet environment values.
- Compose `userns_mode: host` configuration.

The scanner does not claim to determine whether a Podman deployment is actually
running rootless. It identifies explicit configuration evidence that can weaken
namespace isolation; runtime state is outside scope. A `[Service]` systemd
`User=` or `Environment=` entry is not interpreted as a Podman container setting.

### Kubernetes

- Privileged containers, privilege escalation, root execution, writable root
  filesystems, dangerous capabilities, unconfined seccomp/AppArmor, and
  unmasked proc.
- Host network/PID/IPC namespace use and `hostPath` volumes.
- Images without an explicit tag or using `:latest`, and explicit
  service-account token auto-mounting.
- RBAC wildcard permissions, privilege-escalation verbs, Secret read access,
  `cluster-admin` bindings, and anonymous/unauthenticated subjects.
- Kubernetes Secret resources embedded in manifests and literal secret-like
  environment values.
- Missing explicit container security context as a low-severity hardening
  recommendation when no pod-level security context exists.

## Bash menu integration

The adapter is provided at `cli/container_audit.sh`. It resolves the project
root relative to its own location and keeps the menu alive after findings.

Source it once in `cli/hof-dst-menu.sh`, after the script has established its
own paths (the adapter does not depend on the menu's path variable):

```bash
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)/container_audit.sh"
```

Add the new menu label:

```text
[6] Infrastructure as Code (IaC) Security Analysis
[7] Help and Information
[8] Star us on GitHub
```

In the existing menu selection `case` statement, connect option 6:

```bash
6)
    hof_dst_container_audit_menu "$PROJECT_ROOT"
    ;;
```

Use the actual project-root variable already defined by the menu. If its name is
different, pass that existing variable instead. Preserve the existing menu
coloring, logo rendering, and navigation functions; do not replace the menu.

## Tests

Run the focused tests:

```bash
python3 -m pytest -q tools/tests/test_container_audit.py
```

Run the full suite:

```bash
python3 -m pytest -q
```

Check the Bash adapter syntax:

```bash
bash -n cli/container_audit.sh
```

Test coverage includes Dockerfile multi-stage behavior, root and image pinning,
secret redaction, Compose hardening risks, Podman Quadlet section handling and
settings, Kubernetes workloads and namespaces, hostPath mounts, RBAC escalation,
Secret handling, source line references, platform filters, malformed YAML,
malformed Kubernetes object shapes, recursive/deep List aliases, symlink skipping,
non-regular-file skipping, skipped directories, JSON output, and exit behavior.
The bundle installer has separate integration checks for successful installation,
repeat-run idempotency, symlink-parent rejection, and rollback after an injected
failure.

## Limitations and safe interpretation

- This is heuristic static configuration analysis, not a complete security
  assessment or proof that a deployment is secure.
- Docker and Podman image contents, installed packages, daemon configuration,
  running containers, runtime events, and host state are not inspected.
- Kubernetes API servers, live clusters, admission controllers, deployed
  resources, network policies as an effective whole, and cluster state are not
  queried.
- Helm charts and rendered Helm templates are outside this initial scope.
- YAML parsing uses PyYAML's safe loader. Malformed YAML is reported as a scan
  warning and causes exit code `2`. Duplicate YAML mapping keys also produce a
warning and exit code `2`, because parser last-value behavior can hide an earlier
configuration value. Recursive/deep Kubernetes List aliases are bounded and
reported as warnings.
- Secret-like key matching is heuristic. It can produce false positives and
  cannot identify every secret format. Values are redacted in output. Compose
  `env_file` files and external secret providers are not followed.
- Only supported Dockerfile, Containerfile, Compose, Kubernetes YAML, and
  Podman Quadlet files are analyzed. Files larger than 2 MiB, non-regular files,
  and skipped/cache directories are not scanned. Symbolic links are not followed;
  skipped file and directory links produce warnings. Files are opened with no-follow
  semantics where the platform provides them.
- Recursive Kubernetes List aliases and excessively nested List structures are
  skipped with a warning so cyclic YAML references cannot cause unbounded recursion.
- Configuration inheritance, YAML anchors, environment substitutions,
  Compose overrides, image defaults, admission policies, and runtime
  interactions can alter effective security. Review findings against the
  actual deployment model.
- A clean report means only that no configured rule matched in the scanned
  files and no scan warning was raised.

## Operational safety

The scanner opens supported text files for reading only. It does not run
subprocesses, invoke container engines, make network requests, change source
files, or install packages. Manifest-derived control characters and bidi controls
are escaped before report output so untrusted resource names cannot inject
terminal control sequences or visually reorder report text. The Bash adapter only invokes the Python scanner
and returns to the existing menu.

## Reference documentation

The Podman Quadlet checks follow the documented `[Container]` and `[Pod]` sections and their respective unit properties: <https://docs.podman.io/en/v6.2.1/markdown/podman-container.unit.5.html> and <https://docs.podman.io/en/v6.2.1/markdown/podman-pod.unit.5.html>. The `UserNS=` empty-value interpretation follows the documented meaning that an empty value disables user namespaces.

Kubernetes workload checks are informed by the official Pod Security Standards,
security-context documentation, and security checklist:

- <https://kubernetes.io/docs/concepts/security/pod-security-standards/>
- <https://kubernetes.io/docs/tasks/configure-pod-container/security-context/>
- <https://kubernetes.io/docs/concepts/security/security-checklist/>
- <https://kubernetes.io/docs/concepts/security/secrets-good-practices/>
- <https://kubernetes.io/docs/concepts/configuration/secret/>

These references guide rule design; they do not make the scanner a full
Kubernetes policy engine or an implementation of every Restricted profile rule.
