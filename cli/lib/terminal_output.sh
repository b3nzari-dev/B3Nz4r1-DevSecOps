# Sanitized external-command output.
hofdst_run_sanitized() {
    local -a command_status

    if (($# == 0)); then
        printf 'No command supplied.\n' >&2
        return 2
    fi

    "$@" 2>&1 | python3 "$SCRIPT_DIR/lib/sanitize_terminal_output.py"
    command_status=( "${PIPESTATUS[@]}" )

    if (( command_status[1] != 0 )); then
        return "${command_status[1]}"
    fi
    return "${command_status[0]}"
}
