#!/usr/bin/env python3
"""Read-only static security audit for Docker, Podman, and Kubernetes files.

The scanner never executes containers, contacts registries or clusters, or
modifies scanned files. YAML parsing uses PyYAML's safe loader.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import stat
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

try:
    import yaml
    from yaml.nodes import MappingNode, Node, ScalarNode, SequenceNode
except ImportError:  # Dockerfile-only scans remain usable without PyYAML.
    yaml = None
    MappingNode = Node = ScalarNode = SequenceNode = object  # type: ignore[assignment,misc]

TOOL_NAME = "HOF DST Infrastructure as Code (IaC) Security Analysis"
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_FILES = 10_000
MAX_K8S_LIST_DEPTH = 64
SKIP_DIRS = {
    ".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox",
    "dist", "build", "coverage",
}
SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}
SECRET_KEY_RE = re.compile(
    r"(?:pass(?:word|wd)?|secret|token|api[_-]?key|access[_-]?key|"
    r"private[_-]?key|credential|client[_-]?secret)", re.IGNORECASE
)
PLACEHOLDER_RE = re.compile(
    r"(?:\$\{[^}]+\}|\$\([^)]+\)|\b(?:changeme|change_me|replace_me|"
    r"your[_-]?\w+|example|dummy|placeholder|redacted)\b|<[^>]+>)",
    re.IGNORECASE,
)
DANGEROUS_CAPS = {
    "SYS_ADMIN", "SYS_PTRACE", "SYS_MODULE", "SYS_RAWIO", "SYS_BOOT",
    "DAC_READ_SEARCH", "NET_ADMIN", "NET_RAW", "MKNOD", "AUDIT_CONTROL", "ALL",
}
CONTAINER_KINDS = {
    "Pod", "Deployment", "StatefulSet", "DaemonSet", "Job",
    "CronJob", "ReplicaSet", "ReplicationController",
}


@dataclass(frozen=True)
class Finding:
    rule_id: str
    platform: str
    severity: str
    file: str
    line: int
    title: str
    detail: str
    remediation: str


@dataclass
class ScanReport:
    target: str
    scanned_files: list[str]
    findings: list[Finding]
    warnings: list[str]

    @property
    def counts(self) -> dict[str, int]:
        counts = Counter(item.severity for item in self.findings)
        return {level: counts.get(level, 0) for level in SEVERITY_ORDER}


def _safe_output_text(value: Any) -> str:
    """Make untrusted file-derived text safe for terminal and JSON reports."""
    bidi_controls = {
        0x061C, 0x200E, 0x200F, 0x202A, 0x202B, 0x202C, 0x202D, 0x202E,
        0x2066, 0x2067, 0x2068, 0x2069,
    }
    safe: list[str] = []
    for character in str(value):
        code = ord(character)
        if code < 0x20 or 0x7F <= code <= 0x9F or code in bidi_controls or 0xD800 <= code <= 0xDFFF or code in {0x2028, 0x2029}:
            safe.append(f"\\x{code:02x}" if code <= 0xFF else f"\\u{code:04x}")
        else:
            safe.append(character)
    return "".join(safe)


def _is_true(value: Any) -> bool:
    return value is True or (isinstance(value, str) and value.strip().lower() in {"true", "yes", "on"})


def _is_false(value: Any) -> bool:
    return value is False or (isinstance(value, str) and value.strip().lower() in {"false", "no", "off"})


def _is_root_user(value: Any) -> bool:
    if value is None:
        return False
    user = str(value).strip().lower()
    if not user:
        return False
    first = user.split(":", 1)[0]
    return first == "root" or first == "0"


def _image_is_unpinned(image: Any) -> bool:
    if not isinstance(image, str):
        return False
    value = image.strip()
    if not value or value.startswith(("$", "${")) or value == "scratch":
        return False
    if "@sha256:" in value:
        return False
    last = value.rsplit("/", 1)[-1]
    if ":" not in last:
        return True
    return last.rsplit(":", 1)[-1].lower() == "latest"


def _is_secret_key(name: Any) -> bool:
    return bool(SECRET_KEY_RE.search(str(name)))


def _string_values(value: Any) -> set[str]:
    if isinstance(value, (list, tuple, set)):
        return {str(item).lower() for item in value}
    if isinstance(value, str):
        return {value.lower()}
    return set()


def _is_real_literal(value: Any) -> bool:
    if value is None or isinstance(value, (dict, list)):
        return False
    raw = str(value).strip()
    if not raw or PLACEHOLDER_RE.search(raw):
        return False
    return not raw.startswith(("${", "$(", "{{", "vault:", "secretref:"))


def _line_for(index: dict[tuple[Any, ...], int], path: tuple[Any, ...], fallback: int = 1) -> int:
    current = path
    while current:
        if current in index:
            return index[current]
        current = current[:-1]
    return index.get((), fallback)


def _duplicate_yaml_keys(node: Node | None) -> list[tuple[str, int]]:
    """Return duplicate scalar mapping keys; YAML duplicate-key semantics vary."""
    duplicates: list[tuple[str, int]] = []
    visited: set[int] = set()

    def walk(current: Node) -> None:
        identity = id(current)
        if identity in visited:
            return
        visited.add(identity)
        if isinstance(current, MappingNode):
            keys: set[str] = set()
            for key_node, value_node in current.value:
                if isinstance(key_node, ScalarNode):
                    key = key_node.value
                    if key in keys:
                        duplicates.append((key, key_node.start_mark.line + 1))
                    else:
                        keys.add(key)
                walk(value_node)
        elif isinstance(current, SequenceNode):
            for child in current.value:
                walk(child)

    if node is not None:
        walk(node)
    return duplicates


def _node_line_index(node: Node | None) -> dict[tuple[Any, ...], int]:
    """Index YAML value paths without repeatedly expanding shared alias nodes.

    PyYAML represents aliases as references to the same node object. A recursion-
    stack guard prevents cycles but still revisits shared DAG branches, allowing a
    small YAML document with repeated aliases to cause exponential traversal.
    Visit each node's children once; alias paths still receive the source mark on
    the alias node, while deeper paths fall back to their nearest indexed parent.
    """
    result: dict[tuple[Any, ...], int] = {}
    visited: set[int] = set()

    def walk(current: Node, path: tuple[Any, ...]) -> None:
        result[path] = current.start_mark.line + 1
        ident = id(current)
        if ident in visited:
            return
        visited.add(ident)
        if isinstance(current, MappingNode):
            for key_node, value_node in current.value:
                if isinstance(key_node, ScalarNode):
                    key = key_node.value
                    walk(value_node, path + (key,))
        elif isinstance(current, SequenceNode):
            for offset, child in enumerate(current.value):
                walk(child, path + (offset,))

    if node is not None:
        walk(node, ())
    return result


class _Auditor:
    def __init__(self, root: Path, platform: str = "all") -> None:
        self.root = root
        self.platform_filter = platform
        self.findings: list[Finding] = []
        self.warnings: list[str] = []
        self.scanned: set[str] = set()
        self._dedupe: set[tuple[str, str, int, str]] = set()

    def add(
        self,
        *,
        rule_id: str,
        platform: str,
        severity: str,
        file: Path,
        line: int,
        title: str,
        detail: str,
        remediation: str,
    ) -> None:
        if self.platform_filter != "all":
            if platform == "Docker/Podman Compose":
                supported_filters = {"docker", "podman"}
            elif platform == "Podman Compose":
                supported_filters = {"podman"}
            else:
                supported_filters = {platform.lower()}
            if self.platform_filter not in supported_filters:
                return
        relative = file.relative_to(self.root).as_posix()
        key = (rule_id, relative, max(1, line), platform)
        if key in self._dedupe:
            return
        self._dedupe.add(key)
        self.findings.append(Finding(
            rule_id=rule_id,
            platform=platform,
            severity=severity,
            file=relative,
            line=max(1, line),
            title=title,
            detail=detail,
            remediation=remediation,
        ))

    def scan_containerfile(self, path: Path, text: str, platform: str) -> None:
        logical: list[tuple[int, str]] = []
        pending = ""
        start_line = 1
        for number, raw in enumerate(text.splitlines(), 1):
            stripped = raw.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if not pending:
                start_line = number
            continuation = stripped.endswith("\\")
            pending += (stripped[:-1] if continuation else stripped) + " "
            if not continuation:
                logical.append((start_line, pending.strip()))
                pending = ""
        if pending:
            logical.append((start_line, pending.strip()))

        final_stage_users: list[tuple[int, str]] = []
        final_stage_from = 1
        for number, instruction in logical:
            match = re.match(r"(?i)^([A-Z]+)\s+(.*)$", instruction)
            if not match:
                continue
            command, argument = match.groups()
            if command == "FROM":
                final_stage_users = []
                final_stage_from = number
                try:
                    tokens = shlex.split(argument)
                except ValueError:
                    tokens = argument.split()
                image = ""
                token_index = 0
                while token_index < len(tokens):
                    token = tokens[token_index]
                    if token == "--platform":
                        token_index += 2
                        continue
                    if token.startswith("--"):
                        token_index += 1
                        continue
                    if token.lower() == "as":
                        break
                    image = token
                    break
                if image and not image.startswith("$") and _image_is_unpinned(image):
                    self.add(
                        rule_id="CTR-IMG-001", platform=platform, severity="MEDIUM", file=path, line=number,
                        title="Base image has no explicit tag or uses latest", detail=f"Base image '{image}' has no explicit tag or uses :latest; a non-latest tag is not proven immutable.",
                        remediation="Pin the base image to an immutable sha256 digest; an explicit reviewed version tag may be retained for readability.",
                    )
            elif command == "USER":
                try:
                    tokens = shlex.split(argument)
                    user = tokens[0] if tokens else ""
                except ValueError:
                    user = argument.split()[0] if argument.split() else ""
                final_stage_users.append((number, user))
            elif command in {"ARG", "ENV"}:
                for key, value in _parse_env_assignments(argument):
                    if _is_secret_key(key) and _is_real_literal(value):
                        self.add(
                            rule_id="CTR-SECRET-001", platform=platform, severity="HIGH", file=path, line=number,
                            title="Possible hard-coded secret in build configuration",
                            detail=f"Instruction assigns a literal value to a secret-like key '{key}'. The value is intentionally redacted.",
                            remediation="Remove the literal secret. Supply it at runtime through a dedicated secret manager or protected build secret mechanism.",
                        )
            elif command == "ADD":
                try:
                    tokens = shlex.split(argument)
                except ValueError:
                    tokens = argument.split()
                if any(token.lower().startswith(("http://", "https://")) for token in tokens[:-1]):
                    self.add(
                        rule_id="CTR-ADD-001", platform=platform, severity="MEDIUM", file=path, line=number,
                        title="Remote URL used with ADD", detail="ADD retrieves a remote resource during the image build.",
                        remediation="Prefer downloading through a verified build step with checksum validation, or COPY a reviewed local artifact.",
                    )

        if final_stage_users:
            final_user_line, final_user = final_stage_users[-1]
            if _is_root_user(final_user):
                self.add(
                    rule_id="CTR-USER-001", platform=platform, severity="HIGH", file=path, line=final_user_line,
                    title="Final image stage explicitly runs as root",
                    detail="The effective USER instruction in the final build stage selects root.",
                    remediation="Create or select a dedicated unprivileged user and set it with USER in the final build stage.",
                )
        else:
            self.add(
                rule_id="CTR-USER-002", platform=platform, severity="MEDIUM", file=path, line=final_stage_from,
                title="Final image stage does not declare a non-root user",
                detail="No USER instruction was found after the final FROM instruction; the image may run as root by default.",
                remediation="Add a dedicated unprivileged user and a USER instruction in the final build stage.",
            )

    def scan_quadlet(self, path: Path, text: str) -> None:
        quadlet_type = "pod" if path.suffix.lower() == ".pod" else "container"
        expected_section = "pod" if quadlet_type == "pod" else "container"
        section = ""

        for number, raw in enumerate(text.splitlines(), 1):
            line = raw.strip()
            if not line or line.startswith(("#", ";")):
                continue
            if line.startswith("[") and line.endswith("]"):
                section = line[1:-1].strip().lower()
                continue
            # Only inspect Podman Quadlet's own section. In particular, a
            # systemd [Service] User= must not be mistaken for Container User=.
            if section != expected_section or "=" not in line:
                continue

            key, value = (part.strip() for part in line.split("=", 1))
            low_key, low_value = key.lower(), value.strip().lower()

            if low_key == "network" and low_value == "host":
                self.add(rule_id="POD-HOST-001", platform="Podman", severity="HIGH", file=path, line=number,
                         title="Host network namespace requested", detail=f"The Quadlet [{expected_section.title()}] Network setting selects host networking.",
                         remediation="Use an isolated bridge, pasta, or private network unless host networking is essential and reviewed.")
            elif low_key == "userns" and low_value == "host":
                self.add(rule_id="POD-USERNS-001", platform="Podman", severity="HIGH", file=path, line=number,
                         title="Host user namespace requested", detail=f"The Quadlet [{expected_section.title()}] UserNS setting selects the host user namespace.",
                         remediation="Prefer an explicitly isolated user namespace such as keep-id or auto, and validate UID/GID mapping requirements.")
            elif low_key == "userns" and low_value in {"", '""', "''"}:
                self.add(rule_id="POD-USERNS-002", platform="Podman", severity="HIGH", file=path, line=number,
                         title="Podman user namespace isolation disabled", detail=f"The Quadlet [{expected_section.title()}] UserNS setting is explicitly empty; Podman documents an empty value as disabling user namespaces.",
                         remediation="Select an explicit user-namespace mapping appropriate to the deployment, such as keep-id or auto, instead of disabling user namespaces.")
            elif low_key == "volume":
                source = value.split(":", 1)[0]
                if re.search(r"/(?:docker|podman)\.sock\b", source, re.IGNORECASE):
                    self.add(rule_id="POD-SOCK-001", platform="Podman", severity="CRITICAL", file=path, line=number,
                             title="Container engine socket is exposed", detail=f"The Quadlet [{expected_section.title()}] Volume setting mounts a Docker or Podman control socket.",
                             remediation="Remove the engine socket mount; access to it can grant control over the host's containers.")
                elif source in {"/", "/root", "/etc", "/proc", "/sys"}:
                    self.add(rule_id="POD-HOSTMOUNT-001", platform="Podman", severity="HIGH", file=path, line=number,
                             title="Sensitive host path mounted into container", detail=f"The Quadlet Volume setting mounts sensitive host path '{source}'.",
                             remediation="Replace broad host mounts with the narrowest required path and make mounts read-only where possible.")
            elif low_key == "podmanargs":
                checks = [
                    (r"--network(?:=|\s+)host\b", "POD-HOST-001", "HIGH", "Host network namespace requested", "Use an isolated container or pod network unless host networking is essential."),
                    (r"--userns(?:=|\s+)host\b", "POD-USERNS-001", "HIGH", "Host user namespace requested", "Prefer an explicitly isolated user namespace such as keep-id or auto."),
                ]
                for pattern, rule_id, severity, title, remediation in checks:
                    if re.search(pattern, low_value):
                        self.add(rule_id=rule_id, platform="Podman", severity=severity, file=path, line=number,
                                 title=title, detail=f"The Quadlet [{expected_section.title()}] PodmanArgs setting requests a risky namespace option.", remediation=remediation)
                if re.search(r"/(?:docker|podman)\.sock\b", value, re.IGNORECASE):
                    self.add(rule_id="POD-SOCK-001", platform="Podman", severity="CRITICAL", file=path, line=number,
                             title="Container engine socket is exposed", detail=f"The Quadlet [{expected_section.title()}] PodmanArgs setting references a Docker or Podman control socket.",
                             remediation="Remove the engine socket mount; access to it can grant control over the host's containers.")

            # The remaining keys are specific to .container [Container] units,
            # not .pod [Pod] units and never systemd [Service] sections.
            if quadlet_type != "container":
                continue

            if low_key == "image" and _image_is_unpinned(value):
                self.add(rule_id="POD-IMG-001", platform="Podman", severity="MEDIUM", file=path, line=number,
                         title="Podman image is not pinned", detail="The Quadlet Image setting lacks a pinned version or digest.",
                         remediation="Use a reviewed version tag and preferably an immutable sha256 digest.")
            elif low_key == "user" and _is_root_user(value):
                self.add(rule_id="POD-USER-001", platform="Podman", severity="HIGH", file=path, line=number,
                         title="Podman container explicitly runs as root", detail="The Quadlet [Container] User setting selects root.",
                         remediation="Configure a dedicated unprivileged container user.")
            elif low_key == "addcapability":
                capabilities = {
                    item.upper().replace("CAP_", "")
                    for item in re.split(r"[\s,]+", value.strip()) if item
                }
                dangerous = sorted(capabilities & DANGEROUS_CAPS)
                self.add(rule_id="POD-CAP-001", platform="Podman", severity="HIGH" if dangerous else "MEDIUM", file=path, line=number,
                         title="Additional Linux capability granted", detail=f"The Quadlet AddCapability setting grants: {', '.join(dangerous or sorted(capabilities))}.",
                         remediation="Remove unnecessary capabilities; dangerous capabilities such as SYS_ADMIN should be treated as exceptional.")
            elif low_key == "adddevice":
                self.add(rule_id="POD-DEVICE-001", platform="Podman", severity="HIGH", file=path, line=number,
                         title="Host device passed into container", detail="The Quadlet AddDevice setting grants access to a host device.",
                         remediation="Remove device passthrough unless essential and restrict the device permissions.")
            elif low_key == "securitylabeldisable" and _is_true(value):
                self.add(rule_id="POD-SEC-001", platform="Podman", severity="HIGH", file=path, line=number,
                         title="SELinux label separation disabled", detail="The Quadlet SecurityLabelDisable setting disables label separation.",
                         remediation="Keep SELinux separation enabled or use a narrowly scoped, reviewed labeling configuration.")
            elif low_key == "seccompprofile" and low_value == "unconfined":
                self.add(rule_id="POD-SEC-002", platform="Podman", severity="HIGH", file=path, line=number,
                         title="Seccomp confinement disabled", detail="The Quadlet SeccompProfile setting selects unconfined.",
                         remediation="Use the default Podman seccomp profile or a narrowly scoped custom profile.")
            elif low_key == "nonewprivileges" and _is_false(value):
                self.add(rule_id="POD-SEC-003", platform="Podman", severity="HIGH", file=path, line=number,
                         title="No-new-privileges restriction disabled", detail="The Quadlet NoNewPrivileges setting is false.",
                         remediation="Set NoNewPrivileges=true unless the workload has a documented requirement otherwise.")
            elif low_key == "readonly" and _is_false(value):
                self.add(rule_id="POD-ROOTFS-001", platform="Podman", severity="MEDIUM", file=path, line=number,
                         title="Container root filesystem is writable", detail="The Quadlet ReadOnly setting is false.",
                         remediation="Set ReadOnly=true and provide writable volumes only where the service requires them.")
            elif low_key == "unmask" and value.strip().upper() == "ALL":
                self.add(rule_id="POD-SEC-004", platform="Podman", severity="HIGH", file=path, line=number,
                         title="All masked paths are unmasked", detail="The Quadlet Unmask setting selects ALL.",
                         remediation="Retain the default masked paths or unmask only the specific path required.")
            elif low_key == "environment":
                for env_key, env_value in _parse_env_assignments(value):
                    if _is_secret_key(env_key) and _is_real_literal(env_value):
                        self.add(rule_id="POD-SECRET-001", platform="Podman", severity="HIGH", file=path, line=number,
                                 title="Possible hard-coded secret in Quadlet environment", detail=f"Literal assigned to '{env_key}'. The value is intentionally redacted.",
                                 remediation="Load secrets through a protected secret source rather than storing literal values in the unit file.")
            elif low_key == "podmanargs":
                checks = [
                    (r"--privileged(?:\s|$)", "POD-PRIV-001", "CRITICAL", "Privileged Podman execution", "Remove --privileged and grant only narrowly scoped capabilities."),
                    (r"--pid(?:=|\s+)host\b|--ipc(?:=|\s+)host\b", "POD-NS-001", "HIGH", "Host process or IPC namespace requested", "Avoid host namespaces; use isolated namespaces."),
                    (r"(?:seccomp|apparmor)=unconfined|label=disable", "POD-SEC-001", "HIGH", "Container security labeling or profile disabled", "Keep default confinement or configure a narrowly scoped custom profile."),
                    (r"no-new-privileges:(?:false|0)\b", "POD-SEC-003", "HIGH", "No-new-privileges restriction disabled", "Enable no-new-privileges unless a documented workload requirement prevents it."),
                ]
                for pattern, rule_id, severity, title, remediation in checks:
                    if re.search(pattern, low_value):
                        self.add(rule_id=rule_id, platform="Podman", severity=severity, file=path, line=number,
                                 title=title, detail="The Quadlet [Container] PodmanArgs setting requests a risky runtime option.", remediation=remediation)
                cap_match = re.search(r"--cap-add(?:=|\s+)([A-Za-z0-9_,]+)", value, re.IGNORECASE)
                if cap_match:
                    caps = {part.upper().replace("CAP_", "") for part in cap_match.group(1).split(",")}
                    dangerous = sorted(caps & DANGEROUS_CAPS)
                    self.add(rule_id="POD-CAP-001", platform="Podman", severity="HIGH" if dangerous else "MEDIUM", file=path, line=number,
                             title="Additional Linux capabilities granted", detail=f"PodmanArgs adds: {', '.join(dangerous or sorted(caps))}.",
                             remediation="Remove unnecessary capabilities; grant only the minimum required permissions.")
                if re.search(r"--device(?:=|\s+)", value, re.IGNORECASE):
                    self.add(rule_id="POD-DEVICE-001", platform="Podman", severity="HIGH", file=path, line=number,
                             title="Host device passed into container", detail="PodmanArgs requests a device passthrough.",
                             remediation="Remove device passthrough unless essential and restrict device permissions.")

    def scan_compose(self, path: Path, data: dict[str, Any], lines: dict[tuple[Any, ...], int]) -> None:
        services = data.get("services")
        if not isinstance(services, dict):
            return
        platform = "Podman Compose" if "podman" in path.name.lower() else "Docker/Podman Compose"
        for service_name, service in services.items():
            if not isinstance(service, dict):
                continue
            base = ("services", service_name)
            service_label = str(service_name)
            image = service.get("image")
            if _image_is_unpinned(image):
                self.add(rule_id="CTR-IMG-002", platform=platform, severity="MEDIUM", file=path,
                         line=_line_for(lines, base + ("image",)), title="Service image is not pinned",
                         detail=f"Service '{service_label}' uses an image without an immutable digest or explicit non-latest tag.",
                         remediation="Pin the image to a reviewed version and preferably an immutable sha256 digest.")
            if _is_true(service.get("privileged")):
                self.add(rule_id="CTR-PRIV-001", platform=platform, severity="CRITICAL", file=path,
                         line=_line_for(lines, base + ("privileged",)), title="Privileged container enabled",
                         detail=f"Service '{service_label}' requests privileged mode.",
                         remediation="Remove privileged mode and grant only the minimum required capabilities and devices.")
            for key, rule_id, title in (
                ("network_mode", "CTR-HOSTNET-001", "Host network namespace requested"),
                ("pid", "CTR-HOSTPID-001", "Host process namespace requested"),
                ("ipc", "CTR-HOSTIPC-001", "Host IPC namespace requested"),
            ):
                if str(service.get(key, "")).strip().lower() == "host":
                    self.add(rule_id=rule_id, platform=platform, severity="HIGH", file=path,
                             line=_line_for(lines, base + (key,)), title=title,
                             detail=f"Service '{service_label}' shares the host {key} namespace.",
                             remediation="Use an isolated namespace unless host sharing is required and formally reviewed.")
            if _is_root_user(service.get("user")):
                self.add(rule_id="CTR-USER-003", platform=platform, severity="HIGH", file=path,
                         line=_line_for(lines, base + ("user",)), title="Service explicitly runs as root",
                         detail=f"Service '{service_label}' selects the root user.",
                         remediation="Set a dedicated unprivileged user in the service or image configuration.")
            if _is_false(service.get("read_only")):
                self.add(rule_id="CTR-ROOTFS-001", platform=platform, severity="MEDIUM", file=path,
                         line=_line_for(lines, base + ("read_only",)), title="Container root filesystem is writable",
                         detail=f"Service '{service_label}' explicitly disables a read-only root filesystem.",
                         remediation="Set read_only: true and provide writable volumes only for paths the service requires.")
            if str(service.get("userns_mode", "")).strip().lower() == "host":
                self.add(rule_id="POD-USERNS-001", platform="Podman" if "podman" in path.name.lower() else platform,
                         severity="HIGH", file=path, line=_line_for(lines, base + ("userns_mode",)),
                         title="Host user namespace requested", detail=f"Service '{service_label}' requests userns_mode: host.",
                         remediation="Prefer rootless Podman or an isolated user namespace such as keep-id where appropriate.")
            cap_add = service.get("cap_add", [])
            if isinstance(cap_add, str):
                cap_add = [cap_add]
            if isinstance(cap_add, list) and cap_add:
                caps = {str(item).upper().replace("CAP_", "") for item in cap_add}
                dangerous = sorted(caps & DANGEROUS_CAPS)
                if dangerous:
                    self.add(rule_id="CTR-CAP-001", platform=platform, severity="HIGH", file=path,
                             line=_line_for(lines, base + ("cap_add",)), title="Dangerous Linux capabilities added",
                             detail=f"Service '{service_label}' adds: {', '.join(dangerous)}.",
                             remediation="Remove unnecessary capabilities; grant only narrowly scoped capabilities after review.")
                else:
                    self.add(rule_id="CTR-CAP-002", platform=platform, severity="MEDIUM", file=path,
                             line=_line_for(lines, base + ("cap_add",)), title="Additional Linux capabilities granted",
                             detail=f"Service '{service_label}' adds capabilities beyond the default set.",
                             remediation="Review each capability and remove every permission not essential to the workload.")
            security_opt = service.get("security_opt", [])
            if isinstance(security_opt, str):
                security_opt = [security_opt]
            for option in security_opt if isinstance(security_opt, list) else []:
                low = str(option).lower().replace(" ", "")
                risky = any(token in low for token in (
                    "seccomp=unconfined", "apparmor=unconfined", "label=disable",
                    "no-new-privileges:false", "no-new-privileges=false",
                ))
                if risky:
                    self.add(rule_id="CTR-SECOPT-001", platform=platform, severity="HIGH", file=path,
                             line=_line_for(lines, base + ("security_opt",)), title="Container security restriction disabled",
                             detail=f"Service '{service_label}' sets a security option that weakens runtime confinement.",
                             remediation="Restore the default security profile or use a narrowly scoped, reviewed exception.")
                    break
            devices = service.get("devices")
            if isinstance(devices, list) and devices:
                self.add(rule_id="CTR-DEVICE-001", platform=platform, severity="HIGH", file=path,
                         line=_line_for(lines, base + ("devices",)), title="Host device passed into container",
                         detail=f"Service '{service_label}' receives one or more host devices.",
                         remediation="Remove device passthrough unless essential; restrict access to the specific required device.")
            for mount in _normalise_mounts(service.get("volumes", [])):
                source = mount.get("source", "")
                target = mount.get("target", "")
                source_lower = source.lower()
                if re.search(r"/(?:var/run|run)/(?:docker|podman)\.sock\b", source_lower):
                    self.add(rule_id="CTR-SOCK-001", platform=platform, severity="CRITICAL", file=path,
                             line=_line_for(lines, base + ("volumes",)), title="Container engine socket is exposed",
                             detail=f"Service '{service_label}' mounts a Docker or Podman control socket into the container.",
                             remediation="Remove the engine socket mount; access to it can grant control over host containers.")
                elif source in {"/", "/root", "/etc", "/proc", "/sys"}:
                    self.add(rule_id="CTR-HOSTMOUNT-001", platform=platform, severity="HIGH", file=path,
                             line=_line_for(lines, base + ("volumes",)), title="Sensitive host path mounted into container",
                             detail=f"Service '{service_label}' mounts sensitive host path '{source}' at '{target}'.",
                             remediation="Replace broad host mounts with the narrowest required path and make mounts read-only where possible.")
            for env_key, env_value in _compose_environment(service.get("environment")):
                if _is_secret_key(env_key) and _is_real_literal(env_value):
                    self.add(rule_id="CTR-SECRET-002", platform=platform, severity="HIGH", file=path,
                             line=_line_for(lines, base + ("environment",)), title="Possible hard-coded secret in Compose environment",
                             detail=f"Service '{service_label}' assigns a literal to '{env_key}'. The value is intentionally redacted.",
                             remediation="Use a protected secret source or environment interpolation backed by a secure external store; do not commit literal secrets.")
            build = service.get("build")
            if isinstance(build, dict):
                for key, value in _compose_environment(build.get("args")):
                    if _is_secret_key(key) and _is_real_literal(value):
                        self.add(rule_id="CTR-SECRET-003", platform=platform, severity="HIGH", file=path,
                                 line=_line_for(lines, base + ("build", "args")), title="Possible hard-coded secret in build arguments",
                                 detail=f"Service '{service_label}' assigns a literal to build argument '{key}'. The value is intentionally redacted.",
                                 remediation="Do not pass secrets through ordinary build arguments; use the build system's dedicated secret mechanism.")

    def scan_kubernetes_document(
        self,
        path: Path,
        data: dict[str, Any],
        lines: dict[tuple[Any, ...], int],
        *,
        _visited: set[int] | None = None,
        _depth: int = 0,
    ) -> None:
        if _visited is None:
            _visited = set()
        relative = path.relative_to(self.root).as_posix()
        if _depth > MAX_K8S_LIST_DEPTH:
            self.warnings.append(
                f"{relative}: Kubernetes List nesting exceeds {MAX_K8S_LIST_DEPTH}; remaining items were not analyzed"
            )
            return
        identity = id(data)
        if identity in _visited:
            self.warnings.append(
                f"{relative}: recursive or repeated Kubernetes List alias skipped"
            )
            return
        _visited.add(identity)
        kind = str(data.get("kind", ""))
        if kind == "List" and isinstance(data.get("items"), list):
            for index, item in enumerate(data["items"]):
                if not isinstance(item, dict):
                    continue
                prefix = ("items", index)
                child_lines = {
                    key[len(prefix):]: value
                    for key, value in lines.items()
                    if key[:len(prefix)] == prefix
                }
                self.scan_kubernetes_document(
                    path, item, child_lines, _visited=_visited, _depth=_depth + 1
                )
            return
        metadata = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}
        name = str(metadata.get("name", "<unnamed>"))
        if kind == "Secret":
            values = data.get("stringData") or data.get("data")
            if isinstance(values, dict) and values:
                self.add(rule_id="K8S-SECRET-001", platform="Kubernetes", severity="MEDIUM", file=path,
                         line=_line_for(lines, ("stringData",) if data.get("stringData") else ("data",)),
                         title="Secret material is embedded in a Kubernetes Secret manifest",
                         detail=f"Secret '{name}' contains data in the manifest. Kubernetes Secret data is base64-encoded, not encrypted by that encoding.",
                         remediation="Use an external secret manager or an encrypted-at-rest secret workflow; restrict repository and cluster access.")
        if kind in {"Role", "ClusterRole"}:
            rules = data.get("rules", [])
            if isinstance(rules, list):
                for index, rule in enumerate(rules):
                    if not isinstance(rule, dict):
                        continue
                    verbs = _string_values(rule.get("verbs", []))
                    resources = _string_values(rule.get("resources", []))
                    dangerous_verbs = verbs & {"escalate", "bind", "impersonate"}
                    wildcards = "*" in verbs or "*" in resources or "*" in _string_values(rule.get("apiGroups", []))
                    secret_read = "secrets" in resources and bool(verbs & {"get", "list", "watch", "*"})
                    if dangerous_verbs:
                        self.add(rule_id="K8S-RBAC-001", platform="Kubernetes", severity="CRITICAL", file=path,
                                 line=_line_for(lines, ("rules", index, "verbs")), title="RBAC role grants privilege-escalation verbs",
                                 detail=f"{kind} '{name}' grants: {', '.join(sorted(dangerous_verbs))}.",
                                 remediation="Remove escalate, bind, and impersonate permissions unless specifically required and independently approved.")
                    elif wildcards:
                        self.add(rule_id="K8S-RBAC-002", platform="Kubernetes", severity="HIGH", file=path,
                                 line=_line_for(lines, ("rules", index)), title="RBAC role uses wildcard permissions",
                                 detail=f"{kind} '{name}' grants wildcard API groups, resources, or verbs.",
                                 remediation="Replace wildcard permissions with the minimum explicit API groups, resources, and verbs required.")
                    elif secret_read:
                        self.add(rule_id="K8S-RBAC-003", platform="Kubernetes", severity="HIGH", file=path,
                                 line=_line_for(lines, ("rules", index)), title="RBAC role can read Kubernetes Secrets",
                                 detail=f"{kind} '{name}' grants read access to Secret resources.",
                                 remediation="Remove Secret read access unless it is essential; scope it to specific namespaces and resources.")
        if kind in {"RoleBinding", "ClusterRoleBinding"}:
            role_ref = data.get("roleRef") if isinstance(data.get("roleRef"), dict) else {}
            if str(role_ref.get("name", "")).lower() == "cluster-admin":
                self.add(rule_id="K8S-RBAC-004", platform="Kubernetes", severity="CRITICAL", file=path,
                         line=_line_for(lines, ("roleRef", "name")), title="Binding grants cluster-admin",
                         detail=f"{kind} '{name}' binds subjects to the cluster-admin role.",
                         remediation="Use a narrowly scoped Role or ClusterRole with only required permissions.")
            subjects = data.get("subjects", [])
            if isinstance(subjects, list):
                for index, subject in enumerate(subjects):
                    if isinstance(subject, dict) and str(subject.get("name", "")).lower() in {"system:anonymous", "system:unauthenticated"}:
                        self.add(rule_id="K8S-RBAC-005", platform="Kubernetes", severity="CRITICAL", file=path,
                                 line=_line_for(lines, ("subjects", index)), title="RBAC binding includes an unauthenticated identity",
                                 detail=f"Binding '{name}' includes {subject.get('name')}.",
                                 remediation="Remove anonymous or unauthenticated subjects and require authenticated identities.")
        if kind not in CONTAINER_KINDS:
            return

        spec = data.get("spec")
        if not isinstance(spec, dict):
            self.warnings.append(
                f"{relative}: Kubernetes {kind} resource has no valid spec mapping; workload was not analyzed"
            )
            return

        pod_path: tuple[Any, ...]
        if kind == "Pod":
            pod_spec: Any = spec
            pod_path = ("spec",)
        elif kind == "CronJob":
            job_template = spec.get("jobTemplate")
            job_spec = job_template.get("spec") if isinstance(job_template, dict) else None
            template = job_spec.get("template") if isinstance(job_spec, dict) else None
            pod_spec = template.get("spec") if isinstance(template, dict) else None
            pod_path = ("spec", "jobTemplate", "spec", "template", "spec")
        else:
            template = spec.get("template")
            pod_spec = template.get("spec") if isinstance(template, dict) else None
            pod_path = ("spec", "template", "spec")
        if not isinstance(pod_spec, dict):
            self.warnings.append(
                f"{relative}: Kubernetes {kind} resource has an unsupported or malformed pod-spec structure; workload was not fully analyzed"
            )
            return

        for key, rule_id, title in (
            ("hostNetwork", "K8S-HOSTNET-001", "Pod uses the host network namespace"),
            ("hostPID", "K8S-HOSTPID-001", "Pod uses the host process namespace"),
            ("hostIPC", "K8S-HOSTIPC-001", "Pod uses the host IPC namespace"),
        ):
            if _is_true(pod_spec.get(key)):
                self.add(rule_id=rule_id, platform="Kubernetes", severity="HIGH", file=path,
                         line=_line_for(lines, pod_path + (key,)), title=title,
                         detail=f"Workload '{name}' sets {key}: true.",
                         remediation="Disable host namespace sharing unless it is essential and formally reviewed.")
        if _is_true(pod_spec.get("automountServiceAccountToken")):
            self.add(rule_id="K8S-SA-001", platform="Kubernetes", severity="MEDIUM", file=path,
                     line=_line_for(lines, pod_path + ("automountServiceAccountToken",)), title="Service account token auto-mount is enabled",
                     detail=f"Workload '{name}' explicitly enables automatic service-account token mounting.",
                     remediation="Set automountServiceAccountToken: false unless the workload must call the Kubernetes API.")
        pod_security = pod_spec.get("securityContext") if isinstance(pod_spec.get("securityContext"), dict) else {}
        pod_seccomp = pod_security.get("seccompProfile") if isinstance(pod_security.get("seccompProfile"), dict) else {}
        if str(pod_seccomp.get("type", "")).lower() == "unconfined":
            self.add(rule_id="K8S-SECCOMP-001", platform="Kubernetes", severity="HIGH", file=path,
                     line=_line_for(lines, pod_path + ("securityContext", "seccompProfile")), title="Pod seccomp confinement is disabled",
                     detail=f"Workload '{name}' selects Unconfined seccomp at pod level.",
                     remediation="Use RuntimeDefault or a narrowly scoped Localhost seccomp profile.")
        if _is_false(pod_security.get("runAsNonRoot")) or str(pod_security.get("runAsUser", "")) == "0":
            self.add(rule_id="K8S-USER-001", platform="Kubernetes", severity="HIGH", file=path,
                     line=_line_for(lines, pod_path + ("securityContext",)), title="Pod security context permits root execution",
                     detail=f"Workload '{name}' sets runAsNonRoot to false or runAsUser to 0.",
                     remediation="Set runAsNonRoot: true and a non-zero runAsUser where the image supports it.")
        volumes = pod_spec.get("volumes", [])
        if isinstance(volumes, list):
            for index, volume in enumerate(volumes):
                if isinstance(volume, dict) and isinstance(volume.get("hostPath"), dict):
                    host_path = str(volume["hostPath"].get("path", "<unspecified>"))
                    self.add(rule_id="K8S-HOSTPATH-001", platform="Kubernetes", severity="HIGH", file=path,
                             line=_line_for(lines, pod_path + ("volumes", index, "hostPath")), title="Pod mounts a hostPath volume",
                             detail=f"Workload '{name}' mounts host path '{host_path}'.",
                             remediation="Prefer a PersistentVolume or another managed volume; restrict and read-only mount host paths when unavoidable.")

        for container_key in ("containers", "initContainers", "ephemeralContainers"):
            containers = pod_spec.get(container_key, [])
            if not isinstance(containers, list):
                continue
            for index, container in enumerate(containers):
                if not isinstance(container, dict):
                    continue
                container_path = pod_path + (container_key, index)
                container_name = str(container.get("name", f"{container_key}[{index}]"))
                image = container.get("image")
                if _image_is_unpinned(image):
                    self.add(rule_id="K8S-IMG-001", platform="Kubernetes", severity="MEDIUM", file=path,
                             line=_line_for(lines, container_path + ("image",)), title="Kubernetes image is not pinned",
                             detail=f"Container '{container_name}' in workload '{name}' uses an unpinned or latest image tag.",
                             remediation="Pin the image to a reviewed version and preferably an immutable sha256 digest.")
                security = container.get("securityContext") if isinstance(container.get("securityContext"), dict) else {}
                if _is_true(security.get("privileged")):
                    self.add(rule_id="K8S-PRIV-001", platform="Kubernetes", severity="CRITICAL", file=path,
                             line=_line_for(lines, container_path + ("securityContext", "privileged")), title="Privileged Kubernetes container enabled",
                             detail=f"Container '{container_name}' in workload '{name}' requests privileged mode.",
                             remediation="Set privileged: false or remove the field; grant only specific capabilities that are essential.")
                if _is_true(security.get("allowPrivilegeEscalation")):
                    self.add(rule_id="K8S-PRIVESC-001", platform="Kubernetes", severity="HIGH", file=path,
                             line=_line_for(lines, container_path + ("securityContext", "allowPrivilegeEscalation")), title="Privilege escalation is explicitly allowed",
                             detail=f"Container '{container_name}' in workload '{name}' sets allowPrivilegeEscalation: true.",
                             remediation="Set allowPrivilegeEscalation: false unless a documented workload requirement prevents it.")
                if _is_false(security.get("runAsNonRoot")) or str(security.get("runAsUser", "")) == "0":
                    self.add(rule_id="K8S-USER-002", platform="Kubernetes", severity="HIGH", file=path,
                             line=_line_for(lines, container_path + ("securityContext",)), title="Container security context permits root execution",
                             detail=f"Container '{container_name}' in workload '{name}' sets runAsNonRoot: false or runAsUser: 0.",
                             remediation="Set runAsNonRoot: true and a non-zero runAsUser where supported.")
                if _is_false(security.get("readOnlyRootFilesystem")):
                    self.add(rule_id="K8S-ROOTFS-001", platform="Kubernetes", severity="MEDIUM", file=path,
                             line=_line_for(lines, container_path + ("securityContext", "readOnlyRootFilesystem")), title="Container root filesystem is writable",
                             detail=f"Container '{container_name}' in workload '{name}' explicitly disables a read-only root filesystem.",
                             remediation="Set readOnlyRootFilesystem: true and provide writable volumes only where required.")
                capabilities = security.get("capabilities") if isinstance(security.get("capabilities"), dict) else {}
                added = capabilities.get("add", [])
                if isinstance(added, list) and added:
                    caps = {str(value).upper().replace("CAP_", "") for value in added}
                    dangerous = sorted(caps & DANGEROUS_CAPS)
                    if dangerous:
                        self.add(rule_id="K8S-CAP-001", platform="Kubernetes", severity="HIGH", file=path,
                                 line=_line_for(lines, container_path + ("securityContext", "capabilities", "add")), title="Dangerous Linux capabilities added",
                                 detail=f"Container '{container_name}' adds: {', '.join(dangerous)}.",
                                 remediation="Remove dangerous capabilities and grant only the minimum required permissions.")
                    else:
                        self.add(rule_id="K8S-CAP-002", platform="Kubernetes", severity="MEDIUM", file=path,
                                 line=_line_for(lines, container_path + ("securityContext", "capabilities", "add")), title="Additional Linux capabilities granted",
                                 detail=f"Container '{container_name}' adds capabilities beyond the default set.",
                                 remediation="Review each capability and remove unnecessary additions.")
                seccomp = security.get("seccompProfile") if isinstance(security.get("seccompProfile"), dict) else {}
                if str(seccomp.get("type", "")).lower() == "unconfined":
                    self.add(rule_id="K8S-SECCOMP-001", platform="Kubernetes", severity="HIGH", file=path,
                             line=_line_for(lines, container_path + ("securityContext", "seccompProfile")), title="Seccomp confinement is disabled",
                             detail=f"Container '{container_name}' in workload '{name}' selects Unconfined seccomp.",
                             remediation="Use RuntimeDefault or a narrowly scoped Localhost seccomp profile.")
                apparmor = security.get("appArmorProfile") if isinstance(security.get("appArmorProfile"), dict) else {}
                if str(apparmor.get("type", "")).lower() == "unconfined":
                    self.add(rule_id="K8S-APPARMOR-001", platform="Kubernetes", severity="HIGH", file=path,
                             line=_line_for(lines, container_path + ("securityContext", "appArmorProfile")), title="AppArmor confinement is disabled",
                             detail=f"Container '{container_name}' in workload '{name}' selects Unconfined AppArmor.",
                             remediation="Use RuntimeDefault or a suitable Localhost AppArmor profile where supported.")
                if str(security.get("procMount", "")).lower() == "unmasked":
                    self.add(rule_id="K8S-PROC-001", platform="Kubernetes", severity="HIGH", file=path,
                             line=_line_for(lines, container_path + ("securityContext", "procMount")), title="Container proc mount is unmasked",
                             detail=f"Container '{container_name}' in workload '{name}' selects Unmasked procMount.",
                             remediation="Use the default masked proc mount unless a documented exception is required.")
                if not security and not pod_security:
                    self.add(rule_id="K8S-CTX-001", platform="Kubernetes", severity="LOW", file=path,
                             line=_line_for(lines, container_path), title="Container has no explicit securityContext",
                             detail=f"Container '{container_name}' in workload '{name}' has no pod-level or container-level securityContext.",
                             remediation="Define explicit runAsNonRoot, allowPrivilegeEscalation, readOnlyRootFilesystem, capability, and seccomp settings appropriate to the workload.")
                env = container.get("env", [])
                if isinstance(env, list):
                    for env_index, entry in enumerate(env):
                        if not isinstance(entry, dict) or "value" not in entry:
                            continue
                        key = entry.get("name", "")
                        value = entry.get("value")
                        if _is_secret_key(key) and _is_real_literal(value):
                            self.add(rule_id="K8S-SECRET-002", platform="Kubernetes", severity="HIGH", file=path,
                                     line=_line_for(lines, container_path + ("env", env_index, "value")), title="Possible hard-coded secret in container environment",
                                     detail=f"Container '{container_name}' assigns a literal to secret-like environment key '{key}'. The value is intentionally redacted.",
                                     remediation="Use secretKeyRef or an external secret manager; do not store literal secret values in workload manifests.")

    def scan_yaml(self, path: Path, text: str) -> None:
        if yaml is None:
            self.warnings.append(f"{path.relative_to(self.root)}: PyYAML is required to analyze YAML files; install PyYAML>=6.0.4,<7")
            return
        try:
            loaded = list(yaml.safe_load_all(text))
            nodes = list(yaml.compose_all(text, Loader=yaml.SafeLoader))
        except (yaml.YAMLError, RecursionError) as exc:
            mark = getattr(exc, "problem_mark", None)
            suffix = f" at line {mark.line + 1}" if mark else ""
            reason = "invalid or excessively nested YAML" if isinstance(exc, RecursionError) else "invalid YAML"
            self.warnings.append(
                f"{path.relative_to(self.root)}: {reason}{suffix}; document was not analyzed"
            )
            return
        for index, document in enumerate(loaded):
            if not isinstance(document, dict):
                continue
            node = nodes[index] if index < len(nodes) else None
            for duplicate_key, duplicate_line in _duplicate_yaml_keys(node):
                self.warnings.append(
                    f"{path.relative_to(self.root)}: duplicate YAML mapping key {duplicate_key!r} at line {duplicate_line}; parser last-value behavior may hide earlier settings"
                )
            lines = _node_line_index(node)
            if isinstance(document.get("services"), dict):
                self.scanned.add(path.relative_to(self.root).as_posix())
                self.scan_compose(path, document, lines)
            elif "compose" in path.name.lower() and isinstance(document, dict):
                self.scanned.add(path.relative_to(self.root).as_posix())
                self.warnings.append(f"{path.relative_to(self.root)}: Compose document has no services mapping")
            elif document.get("apiVersion") and document.get("kind"):
                self.scanned.add(path.relative_to(self.root).as_posix())
                self.scan_kubernetes_document(path, document, lines)

    def scan_file(self, path: Path) -> None:
        relative = path.relative_to(self.root).as_posix()
        if path.is_symlink():
            self.warnings.append(f"{relative}: symbolic link skipped")
            return

        # Open without following symlinks and without blocking on a substituted FIFO.
        # fstat() validates the opened object, avoiding a path-only check/use race.
        flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        try:
            descriptor = os.open(path, flags)
        except OSError as exc:
            if path.is_symlink():
                self.warnings.append(f"{relative}: symbolic link skipped")
            else:
                self.warnings.append(f"{relative}: could not open file ({type(exc).__name__})")
            return

        try:
            metadata = os.fstat(descriptor)
            if not stat.S_ISREG(metadata.st_mode):
                self.warnings.append(f"{relative}: non-regular file skipped")
                return
            if metadata.st_size > MAX_FILE_BYTES:
                self.warnings.append(f"{relative}: file exceeds {MAX_FILE_BYTES} byte scan limit")
                return
            content = bytearray()
            while len(content) <= MAX_FILE_BYTES:
                chunk = os.read(descriptor, min(65536, MAX_FILE_BYTES + 1 - len(content)))
                if not chunk:
                    break
                content.extend(chunk)
            if len(content) > MAX_FILE_BYTES:
                self.warnings.append(f"{relative}: file exceeds {MAX_FILE_BYTES} byte scan limit")
                return
            try:
                text = content.decode("utf-8")
            except UnicodeError:
                self.warnings.append(f"{relative}: could not decode file as UTF-8")
                return
        except OSError as exc:
            self.warnings.append(f"{relative}: could not read file ({type(exc).__name__})")
            return
        finally:
            os.close(descriptor)

        name = path.name.lower()
        if name in {"dockerfile", "containerfile"} or name.startswith(("dockerfile.", "containerfile.")) or name.endswith(".dockerfile"):
            platform = "Podman" if "containerfile" in name else "Docker"
            self.scanned.add(path.relative_to(self.root).as_posix())
            self.scan_containerfile(path, text, platform)
        elif path.suffix.lower() in {".container", ".pod"}:
            self.scanned.add(path.relative_to(self.root).as_posix())
            self.scan_quadlet(path, text)
        elif path.suffix.lower() in {".yml", ".yaml"}:
            self.scan_yaml(path, text)


def _parse_env_assignments(value: str) -> list[tuple[str, str]]:
    try:
        tokens = shlex.split(value, comments=False, posix=True)
    except ValueError:
        tokens = value.split()
    result = []
    if tokens and "=" not in tokens[0] and len(tokens) >= 2:
        return [(tokens[0], " ".join(tokens[1:]))]
    for token in tokens:
        if "=" in token:
            key, raw = token.split("=", 1)
            result.append((key, raw))
    return result


def _compose_environment(value: Any) -> list[tuple[str, Any]]:
    if isinstance(value, dict):
        return [(str(key), item) for key, item in value.items()]
    if isinstance(value, list):
        result = []
        for item in value:
            if isinstance(item, str) and "=" in item:
                key, raw = item.split("=", 1)
                result.append((key, raw))
        return result
    return []


def _normalise_mounts(value: Any) -> list[dict[str, str]]:
    if not isinstance(value, list):
        return []
    result: list[dict[str, str]] = []
    for item in value:
        if isinstance(item, str):
            parts = item.split(":")
            if len(parts) >= 2:
                result.append({"source": parts[0], "target": parts[1]})
        elif isinstance(item, dict) and str(item.get("type", "bind")).lower() == "bind":
            result.append({"source": str(item.get("source", "")), "target": str(item.get("target", ""))})
    return result


def _supported_file(path: Path) -> bool:
    name = path.name.lower()
    return (
        name in {"dockerfile", "containerfile"}
        or name.startswith(("dockerfile.", "containerfile."))
        or name.endswith(".dockerfile")
        or path.suffix.lower() in {".yaml", ".yml", ".container", ".pod"}
    )


def _discover_files(target: Path, root: Path, warnings: list[str]) -> list[Path]:
    if target.is_file():
        if not _supported_file(target):
            raise ValueError("target file must be a Dockerfile, Containerfile, YAML manifest, or Podman Quadlet file")
        return [target]
    files: list[Path] = []
    def on_walk_error(error: OSError) -> None:
        warnings.append(f"{getattr(error, 'filename', target)}: directory could not be read ({type(error).__name__})")

    for current, dirs, names in os.walk(target, topdown=True, followlinks=False, onerror=on_walk_error):
        current_path = Path(current)
        traversable: list[str] = []
        for name in dirs:
            if name in SKIP_DIRS:
                continue
            directory = current_path / name
            if directory.is_symlink():
                warnings.append(f"{directory.relative_to(root)}: symbolic-link directory skipped")
                continue
            traversable.append(name)
        dirs[:] = traversable
        for name in sorted(names):
            candidate = current_path / name
            if candidate.is_symlink():
                warnings.append(f"{candidate.relative_to(root)}: symbolic link skipped")
                continue
            if _supported_file(candidate):
                files.append(candidate)
                if len(files) > MAX_FILES:
                    raise ValueError(f"scan exceeds the {MAX_FILES} file limit")
    return sorted(files, key=lambda item: item.relative_to(root).as_posix().casefold())


def build_report(target: Path, platform: str = "all") -> ScanReport:
    target = target.expanduser()
    if not target.exists():
        raise ValueError("target path does not exist")
    if target.is_symlink():
        raise ValueError("target path must not be a symbolic link")
    resolved = target.resolve(strict=True)
    if not (resolved.is_file() or resolved.is_dir()):
        raise ValueError("target must be a regular file or directory")
    root = resolved.parent if resolved.is_file() else resolved
    auditor = _Auditor(root, platform=platform)
    files = _discover_files(resolved, root, auditor.warnings)
    for path in files:
        auditor.scan_file(path)
    if not auditor.scanned and not auditor.warnings:
        auditor.warnings.append("No supported Docker, Podman, or Kubernetes configuration was found; nothing was analyzed.")
    findings = sorted(
        auditor.findings,
        key=lambda item: (SEVERITY_ORDER.get(item.severity, 99), item.file.casefold(), item.line, item.rule_id),
    )
    safe_findings = [
        Finding(
            rule_id=_safe_output_text(item.rule_id),
            platform=_safe_output_text(item.platform),
            severity=_safe_output_text(item.severity),
            file=_safe_output_text(item.file),
            line=item.line,
            title=_safe_output_text(item.title),
            detail=_safe_output_text(item.detail),
            remediation=_safe_output_text(item.remediation),
        )
        for item in findings
    ]
    return ScanReport(
        target=_safe_output_text(resolved),
        scanned_files=sorted((_safe_output_text(item) for item in auditor.scanned), key=str.casefold),
        findings=safe_findings,
        warnings=[_safe_output_text(item) for item in auditor.warnings],
    )


def _render_text(report: ScanReport) -> str:
    lines = [TOOL_NAME.upper(), "=" * len(TOOL_NAME), f"Target: {report.target}",
             f"Scanned configuration files: {len(report.scanned_files)}", ""]
    if report.findings:
        for item in report.findings:
            lines.extend([
                f"[{item.severity}] {item.rule_id} — {item.title}",
                f"  Platform: {item.platform}",
                f"  Location: {item.file}:{item.line}",
                f"  Finding: {item.detail}",
                f"  Remediation: {item.remediation}",
                "",
            ])
    else:
        lines.append("No configured container security risks detected.")
        lines.append("")
    lines.append("Summary: " + ", ".join(f"{key}={value}" for key, value in report.counts.items()))
    if report.warnings:
        lines.extend(["", "Warnings:"])
        lines.extend(f"  - {warning}" for warning in report.warnings)
    lines.extend([
        "",
        "Assessment method: Read-only static configuration analysis.",
        "Scope: Docker, Podman, and Kubernetes files; no runtime or cluster inspection.",
    ])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only static security analysis for Docker, Podman, and Kubernetes configurations."
    )
    parser.add_argument("path", nargs="?", type=Path, default=Path.cwd(), help="file or directory to scan (default: current directory)")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="output format")
    parser.add_argument("--platform", choices=("all", "docker", "podman", "kubernetes"), default="all",
                        help="limit findings to one platform (default: all)")
    args = parser.parse_args(argv)
    try:
        report = build_report(args.path, platform=args.platform)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        payload = {
            "tool": TOOL_NAME,
            "assessment_method": "read-only static configuration analysis",
            "target": report.target,
            "scanned_files": report.scanned_files,
            "scanned_file_count": len(report.scanned_files),
            "summary": report.counts,
            "findings": [asdict(item) for item in report.findings],
            "warnings": report.warnings,
            "limitations": [
                "Static analysis cannot prove the effective runtime configuration or detect every security issue.",
                "Docker and Podman image contents, registries, running containers, and daemon settings are not inspected.",
                "Kubernetes API servers, live clusters, admission policies, and deployed resources are not queried.",
                "YAML support uses PyYAML safe parsing; unsupported or malformed YAML is reported as a warning.",
                "Secret-like values are heuristically identified and redacted; this is not a complete secret scanner.",
                "Only supported Dockerfile, Containerfile, Compose, Kubernetes YAML, and Podman Quadlet files are analyzed.",
            ],
        }
        print(json.dumps(payload, indent=2))
    else:
        print(_render_text(report))
    if report.warnings:
        return 2
    return 1 if report.findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
