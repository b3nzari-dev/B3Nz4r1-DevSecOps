import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "cli" / "lib"
sys.path.insert(0, str(LIB))

from sanitize_terminal_output import sanitize


def test_ansi_and_osc_sequences_are_escaped():
    value = "\x1b[31mRED\x1b[0m\x1b]52;c;Zm9v\x07"
    result = sanitize(value)
    assert result == r"\x1b[31mRED\x1b[0m\x1b]52;c;Zm9v\x07"
    assert "\x1b" not in result
    assert "\x07" not in result


def test_c1_controls_and_carriage_returns_are_escaped():
    assert sanitize("one\r\x9btwo\x00") == r"one\x0d\x9btwo\x00"


def test_bidi_and_format_controls_are_escaped():
    assert sanitize("safe\u202eevil\u200b") == r"safe\u202eevil\u200b"


def test_unicode_newlines_and_tabs_are_preserved():
    value = "سلام\nHOF-DST\tV1.3\n"
    assert sanitize(value) == value


def test_wrapper_sanitizes_output_and_preserves_status():
    shell_helper = LIB / "terminal_output.sh"
    script = (
        f"source {shlex.quote(str(shell_helper))}\n"
        f"SCRIPT_DIR={shlex.quote(str(ROOT / 'cli'))}\n"
        "hofdst_run_sanitized printf '%b' '\\033[31mSAFE\\033[0m'\n"
    )
    result = subprocess.run(
        ["bash"], input=script, text=True,
        capture_output=True, timeout=5
    )
    assert result.returncode == 0
    assert result.stdout == r"\x1b[31mSAFE\x1b[0m"


def test_wrapper_preserves_failed_command_status():
    shell_helper = LIB / "terminal_output.sh"
    script = (
        f"source {shlex.quote(str(shell_helper))}\n"
        f"SCRIPT_DIR={shlex.quote(str(ROOT / 'cli'))}\n"
        "hofdst_run_sanitized false\n"
        "status=$?\n"
        "[[ $status -eq 1 ]]\n"
    )
    result = subprocess.run(
        ["bash"], input=script, text=True,
        capture_output=True, timeout=5
    )
    assert result.returncode == 0
