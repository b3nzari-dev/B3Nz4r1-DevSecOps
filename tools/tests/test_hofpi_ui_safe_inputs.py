import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MENU = ROOT / "cli/hof-dst-menu.sh"

CASES = [
    (1, "libc6:amd64", ["dpkg-query", "apt-cache"]),
    (2, "openssl-libs", ["rpm", "dnf"]),
    (3, "lib32-glibc", ["pacman"]),
    (4, "musl-dev", ["apk"]),
    (5, "homebrew/core/openssl@3", ["brew"]),
    (6, "PyYAML", ["python3"]),
    (7, "@scope/package-name", ["npm"]),
]


@pytest.mark.parametrize("choice,package,commands", CASES)
def test_valid_package_is_passed_as_one_argument_and_output_sanitized(
    tmp_path, choice, package, commands
):
    fake_bin = tmp_path / "fake-bin"
    fake_bin.mkdir()

    marker = tmp_path / "manager-arguments"

    manager_script = """#!/usr/bin/env bash
printf '%s\\0' "$@" >> "$HOF_DST_ARGS"
printf '\\033[31mFAKE-METADATA\\033[0m\\n'
"""

    for command in commands:
        executable = fake_bin / command

        if command == "python3":
            executable.write_text("""#!/usr/bin/env bash
if [[ "${1:-}" == "-m" && "${2:-}" == "pip" ]]; then
    printf '%s\\0' "$@" >> "$HOF_DST_ARGS"
    printf '\\033[31mFAKE-METADATA\\033[0m\\n'
    exit 0
fi
exec "$HOF_DST_REAL_PYTHON" "$@"
""")
        else:
            executable.write_text(manager_script)

        executable.chmod(0o755)

    env = os.environ.copy()
    env.update({
        "PATH": str(fake_bin) + os.pathsep + env["PATH"],
        "HOME": str(tmp_path),
        "HOF_DST_ARGS": str(marker),
        "HOF_DST_REAL_PYTHON": sys.executable,
        "HOF_DST_KITTY_RELAUNCHED": "1",
        "TERM": "xterm-256color",
        "NO_COLOR": "1",
    })
    env.pop("KITTY_WINDOW_ID", None)

    user_input = f"1\n{choice}\n{package}\n\n0\n0\n\n"

    result = subprocess.run(
        ["bash", str(MENU)],
        input=user_input,
        text=True,
        capture_output=True,
        env=env,
        timeout=15,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert marker.exists(), "Expected package manager was not executed."

    arguments = marker.read_bytes().split(b"\0")
    assert package.encode() in arguments, (
        f"{package!r} was not forwarded as one argument"
    )

    assert r"\x1b[31mFAKE-METADATA\x1b[0m" in result.stdout
    assert "\x1b[31mFAKE-METADATA" not in result.stdout
