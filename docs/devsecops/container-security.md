# Container Security

## Objectives

Reduce the attack surface of container images, protect the image build and
distribution path, and constrain what a container can do at runtime. Containers
share the host kernel; they are not a substitute for host isolation or a complete
security boundary.

## 1. Build safer images

- Use trusted, maintained base images and document their source.
- Prefer minimal images that contain only runtime requirements.
- Pin base image versions and, for high-assurance releases, pin by digest.
- Use multi-stage builds to keep compilers, package managers, and build tools out of runtime images.
- Run as a non-root user unless a documented requirement prevents it.
- Do not copy credentials, local environment files, SSH keys, or private configuration into images.
- Use a restrictive `.dockerignore` to exclude secrets, VCS metadata, caches, and local artifacts.
- Avoid unnecessary packages, shells, and debugging tools in production images.
- Rebuild regularly to incorporate base-image and package security updates.

Example baseline:

```dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install only runtime dependencies from a reviewed lock/requirements file.
COPY requirements.txt .
RUN pip install --no-cache-dir --requirement requirements.txt

COPY --chown=10001:10001 . .
USER 10001:10001

CMD ["python", "-m", "your_application"]
```

This is an illustrative baseline, not a drop-in production image. Replace the
runtime and dependency installation with the project's supported versions and
verified lockfile workflow. Consider a multi-stage build and digest-pinned base
image for production.

## 2. Scan and verify images

- Scan base images and final images for operating-system and language-package vulnerabilities.
- Review severity, exploitability, reachability, and available fixes.
- Generate an SBOM for release images where feasible.
- Record the image digest, source revision, builder, and scan results.
- Sign images or attestations where supported and verify them before deployment.
- Rebuild from trusted inputs after critical base-image or dependency updates.

A scan result is time-bound: newly disclosed vulnerabilities may affect an image
that previously passed. Define rescanning and rebuild triggers.

## 3. Runtime restrictions

Apply controls supported by the runtime and orchestrator:

- Run as a non-root user and avoid privileged containers.
- Drop Linux capabilities and add back only those explicitly required.
- Use a read-only root filesystem where practical.
- Restrict writable mounts and avoid mounting the container runtime socket.
- Set CPU, memory, process, and storage limits.
- Use seccomp and mandatory access-control profiles such as AppArmor or SELinux.
- Avoid host network, host PID, and host IPC namespaces unless required and reviewed.
- Do not use `--privileged` as a troubleshooting shortcut.
- Keep secrets out of environment dumps and inspectable image layers.

## 4. Network and data controls

- Expose only required ports.
- Restrict inbound and outbound traffic with host or orchestrator network policy.
- Use authenticated, encrypted service-to-service communication where appropriate.
- Use dedicated volumes and identities for persistent data.
- Set ownership and permissions on mounted paths deliberately.
- Protect backups and test restoration.
- Avoid placing sensitive data in image layers, logs, or ephemeral container storage.

## 5. Orchestration and host controls

- Patch the container runtime, host OS, orchestrator, and admission components.
- Restrict access to the daemon socket and cluster control plane.
- Use namespace, service-account, and workload-identity boundaries.
- Apply admission policies for privileged mode, host mounts, root users, and image sources.
- Separate workloads by sensitivity and trust level.
- Monitor image changes, container starts, privilege changes, and unusual process or network activity.

## 6. Deployment checklist

- [ ] Image comes from an approved source and has an identifiable digest.
- [ ] Base image and dependencies are maintained and scanned.
- [ ] No secrets or unnecessary build tools are included.
- [ ] Workload runs non-root with minimum capabilities.
- [ ] Filesystem, mounts, namespaces, and resource limits are restricted.
- [ ] Network exposure and egress are intentional.
- [ ] Runtime identity has only required access.
- [ ] Logs, image metadata, and deployment records support investigation.
- [ ] Rebuild, rollback, and recovery procedures are documented.

## References

- [Docker security](https://docs.docker.com/engine/security/)
- [Docker build best practices](https://docs.docker.com/build/building/best-practices/)
- [OWASP Docker Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html)
- [CIS Docker Benchmark](https://www.cisecurity.org/benchmark/docker)
