#!/usr/bin/env bash
# HOF DST menu adapter for the read-only Container & Kubernetes Security Audit.
# Source this file from the main menu; this file does not change the menu itself.

hof_dst_container_audit_menu() {
    local adapter_dir project_root target status requested_target
    adapter_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)" || return 2
    project_root="$(cd -- "$adapter_dir/.." && pwd -P)" || return 2

    if [[ -n "${1:-}" ]]; then
        target="$1"
    elif [[ -t 0 ]]; then
        printf 'Audit target [%s]: ' "$project_root"
        IFS= read -r requested_target || requested_target=""
        target="${requested_target:-$project_root}"
    else
        target="$project_root"
    fi

    if ! command -v python3 >/dev/null 2>&1; then
        printf '\nHOF DST Container Audit requires python3.\n' >&2
        status=2
    elif [[ ! -f "$project_root/tools/container_audit.py" ]]; then
        printf '\nHOF DST Container Audit was not found at: %s\n' "$project_root/tools/container_audit.py" >&2
        status=2
    else
        if python3 "$project_root/tools/container_audit.py" "$target"; then
            status=0
        else
            status=$?
        fi
    fi

    case "$status" in
        0) printf '\nAudit completed: no configured findings.\n' ;;
        1) printf '\nAudit completed: findings require review.\n' ;;
        *) printf '\nAudit incomplete: review errors or warnings above.\n' ;;
    esac

    if [[ -t 0 ]]; then
        printf 'Press Enter to return to the main menu...'
        IFS= read -r _ || true
    fi

    # Keep the menu alive regardless of scanner findings; the scanner's exit
    # status is still visible in its report and through the CLI when run alone.
    return 0
}
