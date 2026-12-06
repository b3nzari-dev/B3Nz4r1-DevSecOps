from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from tools.container_audit import build_report, main


def write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def by_rule(report, rule_id):
    return [finding for finding in report.findings if finding.rule_id == rule_id]


def test_dockerfile_detects_root_latest_and_secret_but_redacts_value(tmp_path):
    write(tmp_path / "Dockerfile", """FROM ubuntu:latest
ARG API_TOKEN=super-secret-value
USER root
CMD [\"sleep\", \"infinity\"]
""")
    report = build_report(tmp_path)

    assert by_rule(report, "CTR-IMG-001")
    assert by_rule(report, "CTR-USER-001")
    secret_findings = by_rule(report, "CTR-SECRET-001")
    assert secret_findings
    assert all("super-secret-value" not in item.detail for item in secret_findings)
    assert report.counts["HIGH"] >= 2


def test_dockerfile_reports_missing_non_root_user_on_final_stage(tmp_path):
    write(tmp_path / "Dockerfile", """FROM builder:2 AS build
RUN make build
FROM runtime:2
COPY --from=build /app /app
""")
    report = build_report(tmp_path)
    finding = by_rule(report, "CTR-USER-002")[0]
    assert finding.line == 3


def test_dockerfile_last_stage_user_overrides_builder_user(tmp_path):
    write(tmp_path / "Dockerfile", """FROM builder:2 AS build
USER root
RUN make build
FROM runtime:2
USER 10001
""")
    report = build_report(tmp_path)
    assert not by_rule(report, "CTR-USER-001")
    assert not by_rule(report, "CTR-USER-002")


def test_podman_containerfile_and_quadlet_are_scanned(tmp_path):
    write(tmp_path / "Containerfile", """FROM alpine:latest
USER 0
""")
    write(tmp_path / "service.container", """[Container]
Image=alpine:latest
User=root
PodmanArgs=--privileged --network=host --userns=host --cap-add=SYS_ADMIN
Network=host
UserNS=host
AddCapability=CAP_SYS_ADMIN
AddDevice=/dev/kvm
SecurityLabelDisable=true
SeccompProfile=unconfined
NoNewPrivileges=false
ReadOnly=false
Unmask=ALL
Volume=/run/user/1000/podman/podman.sock:/run/podman.sock
""")
    report = build_report(tmp_path)
    assert by_rule(report, "CTR-IMG-001")
    assert by_rule(report, "CTR-USER-001")
    assert by_rule(report, "POD-IMG-001")
    assert by_rule(report, "POD-USER-001")
    assert by_rule(report, "POD-PRIV-001")
    assert by_rule(report, "POD-HOST-001")
    assert by_rule(report, "POD-USERNS-001")
    assert by_rule(report, "POD-CAP-001")
    assert by_rule(report, "POD-DEVICE-001")
    assert by_rule(report, "POD-SEC-001")
    assert by_rule(report, "POD-SEC-002")
    assert by_rule(report, "POD-SEC-003")
    assert by_rule(report, "POD-SEC-004")
    assert by_rule(report, "POD-ROOTFS-001")
    assert by_rule(report, "POD-SOCK-001")


def test_compose_detects_privilege_host_namespaces_socket_and_secret(tmp_path):
    write(tmp_path / "compose.yaml", """services:
  api:
    image: example/api:latest
    privileged: true
    read_only: false
    network_mode: host
    pid: host
    cap_add:
      - SYS_ADMIN
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
      - /:/host
    environment:
      API_TOKEN: hard-coded-token-value
""")
    report = build_report(tmp_path)
    for rule_id in (
        "CTR-IMG-002", "CTR-PRIV-001", "CTR-ROOTFS-001", "CTR-HOSTNET-001", "CTR-HOSTPID-001",
        "CTR-CAP-001", "CTR-SOCK-001", "CTR-SECRET-002", "CTR-HOSTMOUNT-001",
    ):
        assert by_rule(report, rule_id), rule_id
    assert all("hard-coded-token-value" not in f.detail for f in report.findings)


def test_compose_line_numbers_point_to_offending_keys(tmp_path):
    path = write(tmp_path / "compose.yml", """services:
  worker:
    privileged: true
""")
    report = build_report(tmp_path)
    finding = by_rule(report, "CTR-PRIV-001")[0]
    assert finding.file == "compose.yml"
    assert finding.line == 3


def test_podman_platform_filter_keeps_podman_compose_findings(tmp_path):
    write(tmp_path / "podman-compose.yaml", """services:
  app:
    image: app:latest
    privileged: true
""")
    report = build_report(tmp_path, platform="podman")
    assert by_rule(report, "CTR-IMG-002")
    assert by_rule(report, "CTR-PRIV-001")
    assert all(item.platform == "Podman Compose" for item in report.findings)


def test_podman_compose_userns_host_is_reported_as_podman(tmp_path):
    write(tmp_path / "podman-compose.yaml", """services:
  app:
    image: app:1.0
    userns_mode: host
""")
    report = build_report(tmp_path, platform="podman")
    finding = by_rule(report, "POD-USERNS-001")[0]
    assert finding.platform == "Podman"


def test_compose_does_not_flag_environment_variable_interpolation(tmp_path):
    write(tmp_path / "compose.yaml", """services:
  app:
    image: app:1.0
    environment:
      API_TOKEN: ${API_TOKEN}
      PASSWORD: CHANGE_ME
""")
    report = build_report(tmp_path)
    assert not by_rule(report, "CTR-SECRET-002")


def test_kubernetes_detects_privileged_host_namespaces_and_hostpath(tmp_path):
    write(tmp_path / "deployment.yaml", """apiVersion: apps/v1
kind: Deployment
metadata:
  name: risky
spec:
  template:
    spec:
      hostNetwork: true
      hostPID: true
      volumes:
        - name: host-root
          hostPath:
            path: /
      containers:
        - name: app
          image: example/app:latest
          securityContext:
            privileged: true
            allowPrivilegeEscalation: true
            readOnlyRootFilesystem: false
""")
    report = build_report(tmp_path)
    for rule_id in (
        "K8S-HOSTNET-001", "K8S-HOSTPID-001", "K8S-HOSTPATH-001", "K8S-IMG-001",
        "K8S-PRIV-001", "K8S-PRIVESC-001", "K8S-ROOTFS-001",
    ):
        assert by_rule(report, rule_id), rule_id


def test_kubernetes_reports_exact_line_for_privileged_flag(tmp_path):
    write(tmp_path / "pod.yaml", """apiVersion: v1
kind: Pod
metadata:
  name: demo
spec:
  containers:
    - name: app
      image: app:1.2
      securityContext:
        privileged: true
""")
    report = build_report(tmp_path)
    finding = by_rule(report, "K8S-PRIV-001")[0]
    assert finding.line == 10


def test_kubernetes_detects_rbac_wildcard_and_escalation(tmp_path):
    write(tmp_path / "role.yaml", """apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: broad
rules:
  - apiGroups: [\"*\"]
    resources: [\"*\"]
    verbs: [\"*\"]
  - apiGroups: [\"\"]
    resources: [\"roles\"]
    verbs: [\"bind\"]
""")
    report = build_report(tmp_path)
    assert by_rule(report, "K8S-RBAC-001")
    assert by_rule(report, "K8S-RBAC-002")


def test_kubernetes_detects_cluster_admin_binding_and_anonymous_subject(tmp_path):
    write(tmp_path / "binding.yaml", """apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: unsafe
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: cluster-admin
subjects:
  - kind: User
    name: system:anonymous
""")
    report = build_report(tmp_path)
    assert by_rule(report, "K8S-RBAC-004")
    assert by_rule(report, "K8S-RBAC-005")


def test_kubernetes_secret_values_are_never_printed(tmp_path):
    write(tmp_path / "secret.yaml", """apiVersion: v1
kind: Secret
metadata:
  name: demo
stringData:
  password: do-not-print-this
""")
    report = build_report(tmp_path)
    findings = by_rule(report, "K8S-SECRET-001")
    assert findings
    assert all("do-not-print-this" not in item.detail for item in findings)


def test_kubernetes_literal_secret_environment_is_redacted(tmp_path):
    write(tmp_path / "pod.yaml", """apiVersion: v1
kind: Pod
metadata:
  name: demo
spec:
  containers:
    - name: app
      image: app:2.0
      env:
        - name: API_TOKEN
          value: very-secret-value
""")
    report = build_report(tmp_path)
    findings = by_rule(report, "K8S-SECRET-002")
    assert findings
    assert all("very-secret-value" not in item.detail for item in findings)


def test_cronjob_pod_spec_is_analyzed(tmp_path):
    write(tmp_path / "cron.yaml", """apiVersion: batch/v1
kind: CronJob
metadata:
  name: risky-job
spec:
  jobTemplate:
    spec:
      template:
        spec:
          hostIPC: true
          containers:
            - name: job
              image: job:1.0
          restartPolicy: Never
""")
    report = build_report(tmp_path)
    assert by_rule(report, "K8S-HOSTIPC-001")


def test_platform_filter_limits_findings(tmp_path):
    write(tmp_path / "Dockerfile", "FROM alpine:latest\nUSER root\n")
    write(tmp_path / "pod.yaml", """apiVersion: v1
kind: Pod
metadata: {name: demo}
spec:
  hostNetwork: true
  containers: [{name: app, image: app:1.0}]
""")
    docker_report = build_report(tmp_path, platform="docker")
    k8s_report = build_report(tmp_path, platform="kubernetes")
    assert docker_report.findings
    assert all(item.platform == "Docker" for item in docker_report.findings)
    assert by_rule(k8s_report, "K8S-HOSTNET-001")
    assert all(item.platform == "Kubernetes" for item in k8s_report.findings)


def test_malformed_yaml_is_reported_as_warning_and_not_clean(tmp_path):
    write(tmp_path / "broken.yaml", "apiVersion: v1\nkind: Pod\nspec: [\n")
    report = build_report(tmp_path)
    assert report.warnings
    assert "invalid YAML" in report.warnings[0]
    assert not report.findings


def test_symlinked_files_are_not_followed(tmp_path):
    source = write(tmp_path / "source", "FROM alpine:latest\nUSER root\n")
    link = tmp_path / "Dockerfile"
    link.symlink_to(source)
    report = build_report(tmp_path)
    assert not report.findings
    assert any("symbolic link skipped" in warning for warning in report.warnings)


def test_skips_dependency_caches_and_git_directories(tmp_path):
    write(tmp_path / ".git" / "Dockerfile", "FROM alpine:latest\n")
    write(tmp_path / ".venv" / "Containerfile", "FROM alpine:latest\n")
    write(tmp_path / "app" / "Dockerfile", "FROM alpine:1.0\nUSER 10001\n")
    report = build_report(tmp_path)
    assert report.scanned_files == ["app/Dockerfile"]
    assert not report.findings


def test_invalid_target_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="does not exist"):
        build_report(tmp_path / "missing")


def test_json_output_contains_scope_limitations_and_redacted_findings(tmp_path, capsys):
    write(tmp_path / "Dockerfile", "FROM alpine:latest\nARG PASSWORD=hidden-password\n")
    code = main([str(tmp_path), "--format", "json"])
    output = capsys.readouterr().out
    payload = json.loads(output)
    assert code == 1
    assert payload["scanned_file_count"] == 1
    assert payload["findings"]
    assert "hidden-password" not in output
    assert any("runtime" in item for item in payload["limitations"])


def test_clean_supported_file_returns_zero(tmp_path):
    write(tmp_path / "Dockerfile", "FROM alpine:3.20@sha256:aaaaaaaa\nUSER 10001\n")
    report = build_report(tmp_path)
    assert not report.findings
    assert not report.warnings



def test_dockerfile_from_platform_option_with_separate_value(tmp_path):
    write(tmp_path / "Dockerfile", """FROM --platform linux/amd64 alpine
USER 10001
""")
    report = build_report(tmp_path)
    finding = by_rule(report, "CTR-IMG-001")[0]
    assert finding.line == 1
    assert "alpine" in finding.detail


def test_kubernetes_detects_unconfined_pod_seccomp_and_container_apparmor(tmp_path):
    write(tmp_path / "pod.yaml", """apiVersion: v1
kind: Pod
metadata:
  name: weak-profiles
spec:
  securityContext:
    seccompProfile:
      type: Unconfined
  containers:
    - name: app
      image: app:1.0
      securityContext:
        appArmorProfile:
          type: Unconfined
""")
    report = build_report(tmp_path)
    assert by_rule(report, "K8S-SECCOMP-001")
    assert by_rule(report, "K8S-APPARMOR-001")


def test_rbac_malformed_scalar_lists_do_not_crash(tmp_path):
    write(tmp_path / "role.yaml", """apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: odd
rules:
  - apiGroups: "*"
    resources: "*"
    verbs: "*"
""")
    report = build_report(tmp_path)
    assert by_rule(report, "K8S-RBAC-002")


def test_kubernetes_list_documents_are_analyzed_with_source_lines(tmp_path):
    write(tmp_path / "list.yaml", """apiVersion: v1
kind: List
items:
  - apiVersion: v1
    kind: Pod
    metadata:
      name: listed
    spec:
      hostNetwork: true
      containers:
        - name: app
          image: app:1.0
""")
    report = build_report(tmp_path)
    finding = by_rule(report, "K8S-HOSTNET-001")[0]
    assert finding.line == 9


def test_unrelated_yaml_is_not_reported_as_a_clean_container_scan(tmp_path):
    write(tmp_path / "settings.yaml", "mode: development\nfeature: true\n")
    report = build_report(tmp_path)
    assert report.scanned_files == []
    assert any("nothing was analyzed" in warning for warning in report.warnings)


def test_empty_directory_is_not_reported_as_clean(tmp_path):
    report = build_report(tmp_path)
    assert report.scanned_files == []
    assert report.warnings

def test_unpinned_image_detector_handles_registry_ports_and_digest():
    from tools.container_audit import _image_is_unpinned

    assert _image_is_unpinned("registry.example:5000/team/app")
    assert not _image_is_unpinned("registry.example:5000/team/app:1.2")
    assert not _image_is_unpinned("registry.example/team/app@sha256:abc123")
    assert _image_is_unpinned("app:latest")


def test_malformed_kubernetes_workload_shapes_warn_instead_of_crashing(tmp_path):
    write(tmp_path / "deployment.yaml", """apiVersion: apps/v1
kind: Deployment
metadata: {name: malformed}
spec: not-a-map
""")
    write(tmp_path / "cronjob.yaml", """apiVersion: batch/v1
kind: CronJob
metadata: {name: malformed-cron}
spec:
  jobTemplate: wrong-shape
""")
    report = build_report(tmp_path)
    assert not report.findings
    assert len(report.warnings) == 2
    assert all("not fully analyzed" in item or "no valid spec mapping" in item for item in report.warnings)


def test_recursive_kubernetes_list_alias_is_skipped_with_warning(tmp_path):
    write(tmp_path / "recursive-list.yaml", """apiVersion: v1
kind: List
metadata: {name: recursive}
items:
  - &self
    apiVersion: v1
    kind: List
    items: [*self]
""")
    report = build_report(tmp_path)
    assert any("recursive or repeated Kubernetes List alias skipped" in item for item in report.warnings)


def test_nested_kubernetes_list_depth_is_bounded(tmp_path):
    document = {"apiVersion": "v1", "kind": "Pod", "metadata": {"name": "deep"},
                "spec": {"containers": [{"name": "app", "image": "app:1.0"}]}}
    for _ in range(70):
        document = {"apiVersion": "v1", "kind": "List", "items": [document]}
    # PyYAML's dump emits an ordinary finite object tree for this fixture.
    import yaml
    write(tmp_path / "deep-list.yaml", yaml.safe_dump(document))
    report = build_report(tmp_path)
    assert any("nesting exceeds" in item for item in report.warnings)


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="named pipes are not supported on this platform")
def test_non_regular_supported_path_is_skipped_without_blocking(tmp_path):
    fifo = tmp_path / "Dockerfile"
    os.mkfifo(fifo)
    report = build_report(tmp_path)
    assert report.scanned_files == []
    assert any("non-regular file skipped" in item for item in report.warnings)


def test_quadlet_container_ignores_systemd_service_user_and_environment(tmp_path):
    write(tmp_path / "service.container", """[Container]
Image=example/app:1.0
[Service]
User=root
Environment=API_TOKEN=host-service-secret
""")
    report = build_report(tmp_path)
    assert not by_rule(report, "POD-USER-001")
    assert not by_rule(report, "POD-SECRET-001")


def test_quadlet_empty_userns_is_reported_as_disabled_isolation(tmp_path):
    write(tmp_path / "service.container", """[Container]
Image=example/app:1.0
UserNS=""
""")
    report = build_report(tmp_path)
    finding = by_rule(report, "POD-USERNS-002")[0]
    assert finding.severity == "HIGH"
    assert "as disabling user namespaces" in finding.detail


def test_pod_quadlet_scans_pod_section_and_ignores_service_section(tmp_path):
    write(tmp_path / "frontend.pod", """[Pod]
Network=host
UserNS=host
Volume=/run/user/1000/podman/podman.sock:/run/podman.sock
[Service]
User=root
""")
    report = build_report(tmp_path)
    assert by_rule(report, "POD-HOST-001")
    assert by_rule(report, "POD-USERNS-001")
    assert by_rule(report, "POD-SOCK-001")
    assert not by_rule(report, "POD-USER-001")


def test_quadlet_addcapability_flags_dangerous_capability_from_list(tmp_path):
    write(tmp_path / "service.container", """[Container]
Image=example/app:1.0
AddCapability=CAP_CHOWN,CAP_SYS_ADMIN
""")
    report = build_report(tmp_path)
    finding = by_rule(report, "POD-CAP-001")[0]
    assert finding.severity == "HIGH"
    assert "SYS_ADMIN" in finding.detail


def test_adding_all_capabilities_is_high_severity(tmp_path):
    write(tmp_path / "compose.yaml", """services:
  app:
    image: app:1.0
    cap_add: [ALL]
""")
    report = build_report(tmp_path)
    finding = by_rule(report, "CTR-CAP-001")[0]
    assert finding.severity == "HIGH"
    assert "ALL" in finding.detail


def test_duplicate_yaml_mapping_keys_warn_instead_of_hiding_prior_settings(tmp_path):
    write(tmp_path / "compose.yaml", """services:
  app:
    image: app:1.0
    privileged: true
    privileged: false
""")
    report = build_report(tmp_path)
    assert not by_rule(report, "CTR-PRIV-001")
    assert any("duplicate YAML mapping key 'privileged'" in item for item in report.warnings)


def test_untrusted_terminal_controls_are_escaped_in_finding_output(tmp_path, capsys):
    write(tmp_path / "compose.yaml", "services:\n  \"api\\u001b[2J\":\n    image: app:1.0\n    privileged: true\n")
    code = main([str(tmp_path)])
    output = capsys.readouterr().out
    assert code == 1
    assert "\\x1b" in output
    assert "\x1b" not in output


def test_symlinked_directories_are_skipped_with_warning(tmp_path):
    outside = tmp_path / ".git"
    write(outside / "Dockerfile", "FROM alpine:latest\nUSER root\n")
    link = tmp_path / "linked-configs"
    link.symlink_to(outside, target_is_directory=True)
    report = build_report(tmp_path)
    assert report.scanned_files == []
    assert any("symbolic-link directory skipped" in item for item in report.warnings)


def test_yaml_alias_graph_line_index_visits_shared_nodes_once():
    import yaml
    from tools.container_audit import _node_line_index

    lines = ["a0: &a0 [leaf]"]
    for index in range(1, 30):
        lines.append(f"a{index}: &a{index} [*a{index - 1}, *a{index - 1}]")
    node = yaml.compose("\n".join(lines), Loader=yaml.SafeLoader)

    # A recursion-stack-only walk expands this small alias DAG exponentially.
    # A graph-aware walk records a bounded number of source paths instead.
    index = _node_line_index(node)
    assert len(index) < 500
    assert () in index
