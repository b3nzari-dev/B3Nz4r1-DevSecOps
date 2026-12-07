#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
TEST_HOME="$(mktemp -d "${TMPDIR:-/tmp}/hofdst-v1.3-test.XXXXXX")"

cleanup() { rm -rf -- "$TEST_HOME"; }
trap cleanup EXIT

export HOME="$TEST_HOME"
export XDG_DATA_HOME="$TEST_HOME/.local/share"

printf '\n=== ISOLATED V1.3 INSTALL TEST ===\n'
bash "$ROOT/packaging/v1.3/install.sh"

APP="$XDG_DATA_HOME/hof-dst/V1.3"
BIN="$HOME/.local/bin"

printf '\n=== INSTALLED FILE CHECKS ===\n'
test -f "$APP/.hof-dst-install"
test -s "$APP/RELEASE-INFO.txt"
grep -Fq "HOF DST V1.3" "$APP/RELEASE-INFO.txt"
echo "Release metadata: verified"
test -s "$APP/cli/assets/hof-dst-logo-58.ans"
test -f "$APP/tools/repo_hygiene.py"
test -s "$APP/tools/container_audit.py"
test -s "$APP/cli/container_audit.sh"
test -s "$APP/requirements-runtime.txt"
test -x "$APP/.venv/bin/python"
"$APP/.venv/bin/python" -c 'import yaml; print("Installed PyYAML:", yaml.__version__)'
"$APP/.venv/bin/python" "$APP/tools/container_audit.py" --help >/dev/null
grep -Fq 'Infrastructure as Code (IaC) Security Analysis' "$APP/cli/hof-dst-menu.sh"
grep -Fq 'hof_dst_container_audit_menu' "$APP/cli/hof-dst-menu.sh"
test -f "$APP/packaging/v1.3/uninstall.sh"
bash -n "$APP/cli/hof-dst-menu.sh"

printf '\n=== INSTALLED PROJECT TEST SUITE ===\n'
(cd "$APP" && python3 -m pytest tools/tests -q)

printf '\n=== INSTALLED LAUNCHER TEST ===\n'
"$BIN/hofdst-v1.3" --self-test

printf '\n=== ISOLATED UNINSTALL TEST ===\n'
printf 'y\n' | bash "$APP/packaging/v1.3/uninstall.sh"

test ! -e "$APP"
test ! -e "$BIN/hofdst-v1.3"
test ! -e "$BIN/uninstall-hofdst-v1.3"

printf '\nPASS: Installation, launcher and uninstallation verified.\n'
printf 'Temporary test home cleaned automatically on exit.\n'
