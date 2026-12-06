"""Regression tests for HoFPI package identifier validation."""

from pathlib import Path
import shlex
import subprocess


ROOT = Path(__file__).resolve().parents[2]
HELPER = ROOT / "cli" / "lib" / "input_validation.sh"


def run_bash(script):
    return subprocess.run(
        ["bash"],
        input=script,
        text=True,
        capture_output=True,
        timeout=5,
        check=False,
    )


def test_valid_package_identifiers():
    cases = [
        ("debian", "libc6:amd64"),
        ("rpm", "openssl-libs"),
        ("pacman", "lib32-glibc"),
        ("apk", "musl-dev"),
        ("brew", "homebrew/core/openssl@3"),
        ("pip", "PyYAML"),
        ("npm", "@scope/package-name"),
    ]

    script = f"source {shlex.quote(str(HELPER))}\n"
    for manager, name in cases:
        script += (
            f"hofdst_validate_package_name {shlex.quote(manager)} "
            f"{shlex.quote(name)} || exit 10\n"
        )

    result = run_bash(script)
    assert result.returncode == 0, result.stderr


def test_malicious_package_identifiers_are_rejected():
    bad_values = [
        "--help",
        "--config=/tmp/evil",
        "package;id",
        "$(id)",
        "`id`",
        "package\nother",
        "\x1b[31mred",
        "",
        "x" * 215,
    ]

    script = f"source {shlex.quote(str(HELPER))}\n"
    for manager in ("debian", "rpm", "pacman", "apk", "brew", "pip", "npm"):
        for value in bad_values:
            script += (
                f"if hofdst_validate_package_name {shlex.quote(manager)} "
                f"{shlex.quote(value)}; then "
                f"echo 'Unexpected acceptance: {manager}' >&2; exit 11; fi\n"
            )

    result = run_bash(script)
    assert result.returncode == 0, result.stderr


def test_unknown_manager_is_rejected():
    script = (
        f"source {shlex.quote(str(HELPER))}\n"
        "if hofdst_validate_package_name unknown package; then exit 12; else exit 0; fi\n"
    )
    result = run_bash(script)
    assert result.returncode == 0, result.stderr
