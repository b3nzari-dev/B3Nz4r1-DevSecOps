#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

die() {
    printf 'ERROR: %s\n' "$*" >&2
    exit 1
}

[[ "${EUID:-$(id -u)}" -ne 0 ]] ||
    die "Run as the installing user, not root."

for cmd in bash grep stat; do
    command -v "$cmd" >/dev/null 2>&1 || die "Missing command: $cmd"
done

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
APP_ROOT="$(cd -- "$SCRIPT_DIR/../.." && pwd -P)"
APP_PARENT="$(dirname -- "$APP_ROOT")"

source "$APP_ROOT/packaging/v1.3/path_safety.sh"

[[ "$(basename -- "$APP_ROOT")" == "V1.3" ]] ||
    die "Unexpected installation directory."
[[ "$(basename -- "$APP_PARENT")" == "hof-dst" ]] ||
    die "Unexpected installation parent."
[[ "$APP_ROOT" != "/" && "$APP_PARENT" != "/" ]] ||
    die "Unsafe deletion target."

hofdst_require_owned_dir "$APP_PARENT" ||
    die "Installation parent is not safely owned by this user."
hofdst_require_owned_dir "$APP_ROOT" ||
    die "Installation directory is not safely owned by this user."

MARKER="$APP_ROOT/.hof-dst-install"
[[ -f "$MARKER" && ! -L "$MARKER" ]] ||
    die "Managed installation marker missing or unsafe."

hofdst_require_owned_file "$MARKER" ||
    die "Installation marker is not safely owned."

grep -qx 'HOF-DST-MANAGED-INSTALL' "$MARKER" ||
    die "Invalid installation marker."
grep -qx 'VERSION=1.3' "$MARKER" ||
    die "This uninstaller only removes V1.3."
grep -qx "OWNER_UID=$EUID" "$MARKER" ||
    die "Installation belongs to another user."
grep -Fxq "INSTALL_PARENT=$APP_PARENT" "$MARKER" ||
    die "Installation parent does not match."

HOME_REAL="$(cd -- "$HOME" && pwd -P)" ||
    die "Cannot resolve user home."
hofdst_require_owned_dir "$HOME_REAL" ||
    die "User home ownership or permissions are unsafe."

LOCAL_DIR="$HOME_REAL/.local"
BIN_DIR="$LOCAL_DIR/bin"

if [[ -L "$LOCAL_DIR" || -L "$BIN_DIR" ]]; then
    die "Refusing symlinked launcher directory."
fi

if [[ -d "$LOCAL_DIR" ]]; then
    hofdst_require_owned_dir "$LOCAL_DIR" ||
        die "Unsafe user-local directory."
fi

if [[ -d "$BIN_DIR" ]]; then
    hofdst_require_owned_dir "$BIN_DIR" ||
        die "Unsafe launcher directory."
fi

printf 'Remove HOF-DST V1.3 from %s? [y/N]: ' "$APP_ROOT"
IFS= read -r answer || answer=""
[[ "$answer" =~ ^[Yy]$ ]] || {
    printf 'Uninstallation cancelled.\n'
    exit 0
}

for name in hofdst-v1.3 uninstall-hofdst-v1.3; do
    file="$BIN_DIR/$name"

    if [[ -L "$file" ]]; then
        printf 'Skipping symlinked launcher: %s\n' "$file"
        continue
    fi

    if [[ -e "$file" ]]; then
        if hofdst_require_owned_file "$file" &&
           grep -q '^# HOF_DST_MANAGED_LAUNCHER_V1_3$' "$file"; then
            rm -f -- "$file"
        else
            printf 'Skipping unowned or unmanaged launcher: %s\n' "$file"
        fi
    fi
done

# APP_ROOT was canonicalized and ownership-checked above.
rm -rf -- "$APP_ROOT"

printf '\nHOF-DST V1.3 uninstalled.\n'
printf 'Development project and hofdst shortcut were preserved.\n'
printf 'Previous installation backups were retained.\n'
