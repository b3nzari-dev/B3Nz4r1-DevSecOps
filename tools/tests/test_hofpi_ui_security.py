import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MENU = ROOT / "cli/hof-dst-menu.sh"

MANAGERS = [
    (1, "debian", ["dpkg-query", "apt-cache"]),
    (2, "rpm", ["rpm", "dnf"]),
    (3, "pacman", ["pacman"]),
    (4, "apk", ["apk"]),
    (5, "brew", ["brew"]),
    (6, "pip", ["python3"]),
    (7, "npm", ["npm"]),
]


@pytest.mark.parametrize(
    ("choice", "manager", "commands"), MANAGERS
)
def test_malicious_package_input_never_reaches_manager(
    tmp_path, choice, manager, commands
):
    fake_bin = tmp_path / "fake-bin"
    fake_bin.mkdir()

    marker = tmp_path / "manager-executed"

    for command in commands:
        executable = fake_bin / command
        executable.write_text(
            "#!/bin/sh\n"
            'printf "EXECUTED: %s\\n" "$0" >> "$HOF_DST_MARKER"\n'
            "exit 0\n"
        )
        executable.chmod(0o755)

    env = os.environ.copy()
    env["PATH"] = str(fake_bin) + os.pathsep + env["PATH"]
    env["HOME"] = str(tmp_path)
    env["HOF_DST_MARKER"] = str(marker)
    env["HOF_DST_KITTY_RELAUNCHED"] = "1"
    env["TERM"] = "xterm-256color"
    env["NO_COLOR"] = "1"
    env.pop("KITTY_WINDOW_ID", None)

    user_input = f"1\n{choice}\n--help\n0\n0\n\n"

    result = subprocess.run(
        ["bash", str(MENU)],
        input=user_input,
        text=True,
        capture_output=True,
        env=env,
        timeout=10,
        check=False,
    )

    assert "Invalid" in result.stdout, result.stdout + result.stderr
    assert not marker.exists(), (
        f"Malicious input reached a package manager: {manager}"
    )
