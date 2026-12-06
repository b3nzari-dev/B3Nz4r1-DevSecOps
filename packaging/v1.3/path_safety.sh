#!/usr/bin/env bash
# HOF-DST V1.3 filesystem ownership and permission checks.

hofdst_require_owned_dir() {
    local path="${1:-}" owner mode mode_value

    [[ "$path" == /* && -d "$path" && ! -L "$path" ]] || return 1

    owner="$(stat -c '%u' -- "$path")" || return 1
    [[ "$owner" == "${EUID:-$(id -u)}" ]] || return 1

    mode="$(stat -c '%a' -- "$path")" || return 1
    [[ "$mode" =~ ^[0-7]{3,4}$ ]] || return 1

    mode_value=$((8#$mode))
    (( (mode_value & 18) == 0 ))
}

hofdst_require_owned_file() {
    local path="${1:-}" owner mode mode_value

    [[ "$path" == /* && -f "$path" && ! -L "$path" ]] || return 1

    owner="$(stat -c '%u' -- "$path")" || return 1
    [[ "$owner" == "${EUID:-$(id -u)}" ]] || return 1

    mode="$(stat -c '%a' -- "$path")" || return 1
    [[ "$mode" =~ ^[0-7]{3,4}$ ]] || return 1

    mode_value=$((8#$mode))
    (( (mode_value & 18) == 0 ))
}
