#!/usr/bin/env bash
# HOF-DST package identifier validation.
# These functions validate identifiers; they never execute user input.

hofdst_validate_package_name() {
    local manager="${1:-}"
    local name="${2:-}"

    [[ -n "$name" && ${#name} -le 214 ]] || return 1

    case "$manager" in
        debian)
            [[ "$name" =~ ^[a-z0-9][a-z0-9+.-]*(:[a-z0-9][a-z0-9-]*)?$ ]]
            ;;
        rpm)
            [[ "$name" =~ ^[A-Za-z0-9][A-Za-z0-9+._-]*$ ]]
            ;;
        pacman)
            [[ "$name" =~ ^[A-Za-z0-9][A-Za-z0-9+._-]*$ ]]
            ;;
        apk)
            [[ "$name" =~ ^[A-Za-z0-9][A-Za-z0-9+._-]*$ ]]
            ;;
        brew)
            [[ "$name" =~ ^[A-Za-z0-9][A-Za-z0-9+._@-]*(/[A-Za-z0-9][A-Za-z0-9+._@-]*){0,2}$ ]] &&
                [[ "$name" != *".."* ]]
            ;;
        pip)
            [[ "$name" =~ ^[A-Za-z0-9]([A-Za-z0-9._-]*[A-Za-z0-9])?$ ]]
            ;;
        npm)
            [[ "$name" =~ ^(@[a-z0-9][a-z0-9._-]*/)?[a-z0-9][a-z0-9._-]*$ ]]
            ;;
        *)
            return 1
            ;;
    esac
}
