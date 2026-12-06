#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

VERSION="1.3"
DIE() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

[[ "${EUID:-$(id -u)}" -ne 0 ]] ||
    DIE "Run as a normal user, not root."

[[ "$(uname -s)" == Linux ]] || DIE "Linux is required."
[[ "$(uname -m)" == x86_64 ]] || DIE "x86_64 is required."

for cmd in bash python3 tar sha256sum grep mktemp stat realpath; do
    command -v "$cmd" >/dev/null 2>&1 || DIE "Missing command: $cmd"
done

python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' ||
    DIE "Python 3.11 or newer is required."

SOURCE_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"

[[ -f "$SOURCE_ROOT/packaging/v1.3/path_safety.sh" ]] ||
    DIE "Installer path-safety helper missing."
source "$SOURCE_ROOT/packaging/v1.3/path_safety.sh"

MENU="$SOURCE_ROOT/cli/hof-dst-menu.sh"

[[ -f "$MENU" ]] || DIE "Menu missing."
[[ -f "$SOURCE_ROOT/README.md" ]] || DIE "README missing."
[[ -f "$SOURCE_ROOT/LICENSE" ]] || DIE "LICENSE missing."
[[ -s "$SOURCE_ROOT/cli/assets/hof-dst-logo-58.ans" ]] || DIE "Logo missing."
[[ -s "$SOURCE_ROOT/branding/hof-dst-master.png" ]] || DIE "Master branding missing."
[[ -f "$SOURCE_ROOT/packaging/v1.3/uninstall.sh" ]] || DIE "Uninstaller missing."

for required_file in \
    tools/safe_fs.py \
    tools/container_audit.py \
    cli/container_audit.sh \
    requirements-runtime.txt \
    cli/lib/input_validation.sh \
    cli/lib/terminal_output.sh \
    cli/lib/sanitize_terminal_output.py; do
    [[ -s "$SOURCE_ROOT/$required_file" ]] ||
        DIE "Required security component missing: $required_file"
done

grep -Fq 'package_inspector() {' "$MENU" || DIE "HoFPI missing."
grep -Fq 'data_integrity() {' "$MENU" || DIE "SHA-256 module missing."
grep -Fq 'Infrastructure as Code (IaC) Security Analysis' "$MENU" ||
    DIE "IaC menu entry missing."
grep -Fq 'hof_dst_container_audit_menu' "$MENU" ||
    DIE "IaC dispatcher missing."
grep -Fq 'container_audit.sh' "$MENU" || DIE "IaC adapter missing."

COUNT="$(grep -Ec '^[[:space:]]*5\) data_integrity ;;$' "$MENU" || true)"
[[ "$COUNT" == 1 ]] || DIE "SHA-256 dispatch is not unique."

for label in \
    "Debian/Linux — dpkg and APT" \
    "Red Hat/Fedora — DNF and RPM" \
    "Arch Linux — pacman" \
    "Alpine Linux — APK" \
    "macOS/Linux — Homebrew" \
    "Python — pip" \
    "JavaScript — npm"; do
    grep -Fq "$label" "$MENU" || DIE "HoFPI entry missing: $label"
done

bash -n "$MENU" || DIE "Menu syntax failure."

[[ -n "${HOME:-}" && -d "$HOME" ]] || DIE "Invalid HOME directory."
HOME_REAL="$(cd -- "$HOME" && pwd -P)"
hofdst_require_owned_dir "$HOME_REAL" || DIE "HOME ownership or permissions are unsafe."

LOCAL_DIR="$HOME_REAL/.local"
[[ ! -L "$LOCAL_DIR" ]] || DIE "Refusing symlinked .local directory."
mkdir -p -m 700 -- "$LOCAL_DIR"
hofdst_require_owned_dir "$LOCAL_DIR" || DIE "Unsafe .local directory."

BIN_DIR="$LOCAL_DIR/bin"
[[ ! -L "$BIN_DIR" ]] || DIE "Refusing symlinked launcher directory."
mkdir -p -m 700 -- "$BIN_DIR"
hofdst_require_owned_dir "$BIN_DIR" || DIE "Unsafe launcher directory."

DATA_HOME="${XDG_DATA_HOME:-$LOCAL_DIR/share}"
[[ "$DATA_HOME" == /* ]] || DIE "XDG_DATA_HOME must be absolute."
[[ ! -L "$DATA_HOME" ]] || DIE "Refusing symlinked XDG_DATA_HOME."

mkdir -p -m 700 -- "$DATA_HOME"
hofdst_require_owned_dir "$DATA_HOME" || DIE "Unsafe XDG data directory."
DATA_HOME="$(cd -- "$DATA_HOME" && pwd -P)"

APP_PARENT="$DATA_HOME/hof-dst"
[[ ! -L "$APP_PARENT" ]] || DIE "Refusing symlinked HOF-DST installation parent."
mkdir -p -m 700 -- "$APP_PARENT"
hofdst_require_owned_dir "$APP_PARENT" || DIE "Unsafe HOF-DST installation parent."
APP_PARENT="$(cd -- "$APP_PARENT" && pwd -P)"

INSTALL_DIR="$APP_PARENT/V1.3"
LAUNCHER="$BIN_DIR/hofdst-v1.3"
UNINSTALLER_LAUNCHER="$BIN_DIR/uninstall-hofdst-v1.3"

for file in "$LAUNCHER" "$UNINSTALLER_LAUNCHER"; do
    [[ ! -L "$file" ]] || DIE "Refusing symlinked launcher: $file"

    if [[ -e "$file" ]]; then
        hofdst_require_owned_file "$file" ||
            DIE "Unsafe or unowned launcher: $file"
        grep -q '^# HOF_DST_MANAGED_LAUNCHER_V1_3$' "$file" ||
            DIE "Refusing to overwrite unrelated file: $file"
    fi
done

WORK_DIR="$(mktemp -d "$APP_PARENT/.install-v1.3.XXXXXX")"
hofdst_require_owned_dir "$WORK_DIR" || DIE "Unsafe staging directory."

OLD_BACKUP=""
NEW_INSTALLED=0
SUCCESS=0

LAUNCHER_EXISTED=0
UNINSTALLER_EXISTED=0
LAUNCHER_INSTALLED=0
UNINSTALLER_INSTALLED=0

cleanup() {
    status=$?

    if [[ "$SUCCESS" != 1 ]]; then
        if [[ "$LAUNCHER_INSTALLED" == 1 ]]; then
            if [[ "$LAUNCHER_EXISTED" == 1 ]]; then
                mv -f -- "$WORK_DIR/launcher.previous" "$LAUNCHER" || true
            else
                rm -f -- "$LAUNCHER"
            fi
        fi

        if [[ "$UNINSTALLER_INSTALLED" == 1 ]]; then
            if [[ "$UNINSTALLER_EXISTED" == 1 ]]; then
                mv -f -- "$WORK_DIR/uninstaller-launcher.previous" "$UNINSTALLER_LAUNCHER" || true
            else
                rm -f -- "$UNINSTALLER_LAUNCHER"
            fi
        fi

        if [[ "$NEW_INSTALLED" == 1 && -d "$INSTALL_DIR" && ! -L "$INSTALL_DIR" ]]; then
            rm -rf -- "$INSTALL_DIR"
        fi

        if [[ -n "$OLD_BACKUP" && -d "$OLD_BACKUP" &&
              ! -L "$OLD_BACKUP" && ! -e "$INSTALL_DIR" &&
              ! -L "$INSTALL_DIR" ]]; then
            mv -- "$OLD_BACKUP" "$INSTALL_DIR" || true
        fi
    fi

    if [[ -n "$WORK_DIR" && -d "$WORK_DIR" && ! -L "$WORK_DIR" ]]; then
        rm -rf -- "$WORK_DIR"
    fi

    return "$status"
}
trap cleanup EXIT

if [[ -e "$LAUNCHER" ]]; then
    cp -p -- "$LAUNCHER" "$WORK_DIR/launcher.previous"
    LAUNCHER_EXISTED=1
fi

if [[ -e "$UNINSTALLER_LAUNCHER" ]]; then
    cp -p -- "$UNINSTALLER_LAUNCHER" "$WORK_DIR/uninstaller-launcher.previous"
    UNINSTALLER_EXISTED=1
fi

STAGE="$WORK_DIR/app"
mkdir -p "$STAGE"

printf '\n=== STAGING HOF-DST V1.3 ===\n'

tar -C "$SOURCE_ROOT" \
    --exclude='./.git' \
    --exclude='*/.git' \
    --exclude='./dist' \
    --exclude='*/dist' \
    --exclude='./backups' \
    --exclude='./backups/*' \
    --exclude='./branding/hof-dst-purple-black-white*' \
    --exclude='./hof-dst-logo.ans' \
    --exclude='./hof-dst-logo.ans.sha256' \
    --exclude='./cli/assets/hof-dst-logo.ans' \
    --exclude='./.env*' \
    --exclude='*/.env' \
    --exclude='*/.env.*' \
    --exclude='./.venv' \
    --exclude='./venv' \
    --exclude='*/node_modules' \
    --exclude='*/__pycache__' \
    --exclude='*/.pytest_cache' \
    --exclude='*.pyc' \
    --exclude='*.zip' \
    --exclude='*.tar.gz' \
    --exclude='*.log' \
    --exclude='*.before-*' \
    --exclude='*.original-*' \
    --exclude='*.pre-*' \
    --exclude='*.backup*' \
    --exclude='*~' \
    -cf - . | tar -C "$STAGE" -xf -

python3 - "$STAGE" <<'STAGECHECK'
import os
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve(strict=True)

for item in root.rglob("*"):
    if not item.is_symlink():
        continue

    link = os.readlink(item)
    if os.path.isabs(link):
        raise SystemExit(f"Absolute symlink rejected: {item}")

    resolved = (item.parent / link).resolve()
    try:
        resolved.relative_to(root)
    except ValueError:
        raise SystemExit(f"Symlink escapes installation tree: {item}")

STAGECHECK

bash -n "$STAGE/cli/hof-dst-menu.sh"
[[ -s "$STAGE/cli/assets/hof-dst-logo-58.ans" ]] ||
    DIE "Staged logo missing."
for required_file in \
    tools/safe_fs.py \
    tools/repo_hygiene.py \
    tools/dependency_inventory.py \
    tools/workflow_audit.py \
    tools/container_audit.py \
    cli/container_audit.sh \
    requirements-runtime.txt \
    cli/lib/input_validation.sh \
    cli/lib/terminal_output.sh \
    cli/lib/sanitize_terminal_output.py \
    packaging/v1.3/path_safety.sh \
    packaging/v1.3/uninstall.sh; do
    [[ -s "$STAGE/$required_file" ]] ||
        DIE "Staged security component missing: $required_file"
done

printf 'HOF-DST-MANAGED-INSTALL\nVERSION=%s\nOWNER_UID=%s\nINSTALL_PARENT=%s\n' \
    "$VERSION" "$EUID" "$APP_PARENT" > "$STAGE/.hof-dst-install"

printf -v APP_ROOT_Q '%q' "$INSTALL_DIR"

cat > "$WORK_DIR/launcher" <<EOF
#!/usr/bin/env bash
# HOF_DST_MANAGED_LAUNCHER_V1_3
set -Eeuo pipefail
APP_ROOT=$APP_ROOT_Q
export PYTHON="\$APP_ROOT/.venv/bin/python"
export PATH="\$APP_ROOT/.venv/bin:\$PATH"
MENU="\$APP_ROOT/cli/hof-dst-menu.sh"

if [[ "\${1:-}" == "--self-test" ]]; then
    [[ -f "\$MENU" ]] && bash -n "\$MENU"
    [[ -s "\$APP_ROOT/cli/assets/hof-dst-logo-58.ans" ]]
    [[ -x "\$APP_ROOT/.venv/bin/python" ]]
    "\$APP_ROOT/.venv/bin/python" -c 'import yaml; v=tuple(int(x) for x in yaml.__version__.split(".")[:3]); raise SystemExit(0 if (6,0,4) <= v < (7,0,0) else 1)'
    printf 'HOF-DST V1.3 launcher OK\n'
    exit 0
fi

if [[ -n "\${KITTY_WINDOW_ID:-}" ]]; then
    exec bash "\$MENU" "\$@"
elif command -v kitty >/dev/null 2>&1; then
    exec kitty --config NONE --directory "\$APP_ROOT" "\$MENU" "\$@"
else
    exec bash "\$MENU" "\$@"
fi
EOF

cat > "$WORK_DIR/uninstaller-launcher" <<EOF
#!/usr/bin/env bash
# HOF_DST_MANAGED_LAUNCHER_V1_3
set -Eeuo pipefail
APP_ROOT=$APP_ROOT_Q
exec bash "\$APP_ROOT/packaging/v1.3/uninstall.sh" "\$@"
EOF

bash -n "$WORK_DIR/launcher"
bash -n "$WORK_DIR/uninstaller-launcher"
chmod 755 "$WORK_DIR/launcher" "$WORK_DIR/uninstaller-launcher"

if [[ -L "$INSTALL_DIR" ]]; then
    DIE "Refusing symlinked installation directory."
fi

if [[ -e "$INSTALL_DIR" ]]; then
    hofdst_require_owned_dir "$INSTALL_DIR" ||
        DIE "Existing installation directory is unsafe or unowned."

    [[ -f "$INSTALL_DIR/.hof-dst-install" &&
       ! -L "$INSTALL_DIR/.hof-dst-install" ]] ||
        DIE "Existing installation marker is missing or unsafe."

    hofdst_require_owned_file "$INSTALL_DIR/.hof-dst-install" ||
        DIE "Existing installation marker is unowned or writable by others."

    grep -qx 'HOF-DST-MANAGED-INSTALL' "$INSTALL_DIR/.hof-dst-install" ||
        DIE "Invalid installation marker."

    grep -qx "OWNER_UID=$EUID" "$INSTALL_DIR/.hof-dst-install" ||
        DIE "Existing installation belongs to another user."

    grep -Fxq "INSTALL_PARENT=$APP_PARENT" "$INSTALL_DIR/.hof-dst-install" ||
        DIE "Existing installation parent does not match."

    printf 'V1.3 already exists. Replace it? [y/N]: '
    IFS= read -r answer || answer=""
    [[ "$answer" =~ ^[Yy]$ ]] || DIE "Replacement cancelled."

    OLD_BACKUP="$APP_PARENT/V1.3.backup.$(date +%Y%m%d-%H%M%S)"
    [[ ! -e "$OLD_BACKUP" ]] || DIE "Backup already exists."
    mv -- "$INSTALL_DIR" "$OLD_BACKUP"
fi

mv -- "$STAGE" "$INSTALL_DIR"
NEW_INSTALLED=1

printf '\n=== PROVISIONING HOF-DST RUNTIME ===\n'
python3 -m venv --copies "$INSTALL_DIR/.venv" ||
    DIE "Virtual environment creation failed. Install Python venv support."

"$INSTALL_DIR/.venv/bin/python" -m pip install \
    --disable-pip-version-check --no-input --only-binary=:all: \
    -r "$INSTALL_DIR/requirements-runtime.txt" ||
    DIE "Runtime dependency installation failed. Check network/package-index access."

"$INSTALL_DIR/.venv/bin/python" -c \
    'import yaml; v=tuple(int(x) for x in yaml.__version__.split(".")[:3]); assert (6,0,4) <= v < (7,0,0); print("PyYAML", yaml.__version__)' ||
    DIE "PyYAML runtime verification failed."

mv -f -- "$WORK_DIR/launcher" "$LAUNCHER"
LAUNCHER_INSTALLED=1
mv -f -- "$WORK_DIR/uninstaller-launcher" "$UNINSTALLER_LAUNCHER"
UNINSTALLER_INSTALLED=1

chmod 755 "$LAUNCHER" "$UNINSTALLER_LAUNCHER"

SUCCESS=1

printf '\nHOF-DST V1.3 INSTALLATION COMPLETE\n'
printf 'Application: %s\n' "$INSTALL_DIR"
printf 'Launcher:    %s\n' "$LAUNCHER"
printf 'Uninstaller: %s\n' "$UNINSTALLER_LAUNCHER"
printf '\nLaunch with: hofdst-v1.3\n'

if [[ ":$PATH:" != *":$BIN_DIR:"* ]]; then
    printf 'Note: add ~/.local/bin to PATH to use the short command.\n'
fi

printf 'Existing hofdst development shortcut remains untouched.\n'
