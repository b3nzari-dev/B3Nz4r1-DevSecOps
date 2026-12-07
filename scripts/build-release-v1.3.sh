#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"

VERSION="1.3"
ARCHIVE="dist/HOF-DST-v1.3-linux-x86_64.tar.gz"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

command -v git >/dev/null
command -v tar >/dev/null
command -v sha256sum >/dev/null

if [[ -n "$(git status --porcelain --untracked-files=all)" ]]; then
    echo "ERROR: working tree is not clean."
    echo "Commit or review all tracked and untracked changes first."
    git status --short
    exit 1
fi

COMMIT="$(git rev-parse HEAD)"
BRANCH="$(git branch --show-current)"

echo "[1/6] Exporting committed source: $COMMIT"
git archive --format=tar HEAD | tar -xf - -C "$STAGE"

echo "[2/6] Removing release-only exclusions from staging"
rm -f "$STAGE"/branding/hof-dst-purple-black-white*.png
rm -f "$STAGE"/cli/assets/hof-dst-logo.ans

echo "[3/6] Writing release metadata"
cat > "$STAGE/RELEASE-INFO.txt" <<EOF
HOF DST V1.3
Hash Over Flow — Developer Security Toolkit

Target: Linux x86_64
Version: ${VERSION}
Git branch: ${BRANCH}
Git commit: ${COMMIT}
License: GNU GPL-3.0-or-later
Copyright: B3Nz4R1-DevSecOps

IaC Security Analysis:
Docker, Podman and Kubernetes.

Runtime:
Python 3.11 or newer
PyYAML >=6.0.4,<7

Installation:
bash packaging/v1.3/install.sh

Uninstallation:
~/.local/bin/uninstall-hofdst-v1.3
EOF

echo "[4/6] Generating file manifest"
(
    cd "$STAGE"
    find . -type f ! -name MANIFEST.sha256 -print0 |
        sort -z |
        xargs -0 sha256sum > MANIFEST.sha256
)

echo "[5/6] Creating release archive"
mkdir -p dist
tar -czf "$ARCHIVE" -C "$STAGE" .

echo "[6/6] Generating and verifying archive checksum"
sha256sum "$ARCHIVE" > "${ARCHIVE}.sha256"
sha256sum -c "${ARCHIVE}.sha256"
tar -tzf "$ARCHIVE" >/dev/null

echo
echo "RELEASE BUILD COMPLETE"
ls -lh "$ARCHIVE" "${ARCHIVE}.sha256"
echo "Commit: $COMMIT"
