"""Filesystem path-safety tests for the V1.3 installer."""

import os
import shlex
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HELPER = ROOT / "packaging/v1.3/path_safety.sh"
INSTALLER = ROOT / "packaging/v1.3/install.sh"


def run_safety(script: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["bash"],
        input=f"source {str(HELPER)!r}\n{script}\n",
        text=True,
        capture_output=True,
        timeout=5,
        check=False,
    )


def test_owned_directory_is_accepted(tmp_path):
    result = run_safety(f"hofdst_require_owned_dir {str(tmp_path)!r}")
    assert result.returncode == 0


def test_symlink_directory_is_rejected(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    link = tmp_path / "link"
    link.symlink_to(target, target_is_directory=True)

    result = run_safety(f"hofdst_require_owned_dir {str(link)!r}")
    assert result.returncode != 0


def test_group_or_world_writable_directory_is_rejected(tmp_path):
    unsafe = tmp_path / "unsafe"
    unsafe.mkdir()
    unsafe.chmod(0o777)

    try:
        result = run_safety(f"hofdst_require_owned_dir {str(unsafe)!r}")
        assert result.returncode != 0
    finally:
        unsafe.chmod(0o700)


def test_owned_regular_file_is_accepted(tmp_path):
    file = tmp_path / "managed-file"
    file.write_text("test")
    file.chmod(0o600)

    result = run_safety(f"hofdst_require_owned_file {str(file)!r}")
    assert result.returncode == 0


def test_symlink_file_is_rejected(tmp_path):
    target = tmp_path / "target"
    target.write_text("protected")
    link = tmp_path / "link"
    link.symlink_to(target)

    result = run_safety(f"hofdst_require_owned_file {str(link)!r}")
    assert result.returncode != 0


def test_installer_refuses_symlink_launcher_without_touching_target(tmp_path):
    if os.geteuid() == 0:
        return

    home = tmp_path / "home"
    bin_dir = home / ".local/bin"
    bin_dir.mkdir(parents=True)

    protected = tmp_path / "protected"
    protected.write_text("DO NOT MODIFY")
    (bin_dir / "hofdst-v1.3").symlink_to(protected)

    env = os.environ.copy()
    env["HOME"] = str(home)
    env["XDG_DATA_HOME"] = str(home / ".local/share")

    result = subprocess.run(
        ["bash", str(INSTALLER)],
        env=env,
        text=True,
        capture_output=True,
        timeout=30,
        check=False,
    )

    assert result.returncode != 0
    assert protected.read_text() == "DO NOT MODIFY"


def test_installer_refuses_symlink_xdg_data_home(tmp_path):
    if os.geteuid() == 0:
        return

    home = tmp_path / "home"
    home.mkdir()
    target = tmp_path / "target-data"
    target.mkdir()
    link = home / "redirected-data"
    link.symlink_to(target, target_is_directory=True)

    env = os.environ.copy()
    env["HOME"] = str(home)
    env["XDG_DATA_HOME"] = str(link)

    result = subprocess.run(
        ["bash", str(INSTALLER)],
        env=env,
        text=True,
        capture_output=True,
        timeout=30,
        check=False,
    )

    assert result.returncode != 0
    assert not (target / "hof-dst").exists()

def test_installer_restores_previous_install_and_launchers(tmp_path):
    real_mv = shutil.which("mv")
    assert real_mv is not None
    if os.geteuid() == 0:
        return

    home = tmp_path / "home"
    local = home / ".local"
    data_home = local / "share"
    parent = data_home / "hof-dst"
    app = parent / "V1.3"
    bin_dir = local / "bin"

    app.mkdir(parents=True)
    bin_dir.mkdir(parents=True)

    # The installer intentionally rejects group/world-writable directories.
    for directory in (home, local, data_home, parent, app, bin_dir):
        directory.chmod(0o700)

    (app / "old-version.txt").write_text("ORIGINAL INSTALLATION")
    marker = (
        "HOF-DST-MANAGED-INSTALL\n"
        "VERSION=1.3\n"
        f"OWNER_UID={os.getuid()}\n"
        f"INSTALL_PARENT={parent}\n"
    )
    (app / ".hof-dst-install").write_text(marker)
    (app / ".hof-dst-install").chmod(0o600)

    launcher = bin_dir / "hofdst-v1.3"
    uninstall_launcher = bin_dir / "uninstall-hofdst-v1.3"

    launcher.write_text(
        "#!/usr/bin/env bash\n"
        "# HOF_DST_MANAGED_LAUNCHER_V1_3\n"
        "echo ORIGINAL LAUNCHER\n"
    )
    uninstall_launcher.write_text(
        "#!/usr/bin/env bash\n"
        "# HOF_DST_MANAGED_LAUNCHER_V1_3\n"
        "echo ORIGINAL UNINSTALLER\n"
    )
    launcher.chmod(0o755)
    uninstall_launcher.chmod(0o755)

    fake_bin = tmp_path / "fake-bin"
    fake_bin.mkdir()
    fake_mv = fake_bin / "mv"

    fake_mv.write_text(
        "#!/usr/bin/env bash\n"
        'last="${!#}"\n'
        'source="${@: -2:1}"\n'
        'if [[ "$source" == */uninstaller-launcher && "$last" == */uninstall-hofdst-v1.3 ]]; then\n'
        '  echo "Simulated launcher replacement failure" >&2\n'
        "  exit 73\n"
        "fi\n"
        f"exec {shlex.quote(real_mv)} \"$@\"\n"
    )
    fake_mv.chmod(0o755)

    env = os.environ.copy()
    env["HOME"] = str(home)
    env["XDG_DATA_HOME"] = str(data_home)
    env["PATH"] = str(fake_bin) + os.pathsep + env["PATH"]

    result = subprocess.run(
        ["bash", str(INSTALLER)],
        env=env,
        input="y\n",
        text=True,
        capture_output=True,
        timeout=60,
        check=False,
    )

    assert result.returncode == 73, result.stdout + result.stderr

    assert (app / "old-version.txt").read_text() == "ORIGINAL INSTALLATION"
    assert (app / ".hof-dst-install").read_text() == marker
    assert launcher.read_text().endswith("echo ORIGINAL LAUNCHER\n")
    assert uninstall_launcher.read_text().endswith("echo ORIGINAL UNINSTALLER\n")

    assert not list(parent.glob(".install-v1.3.*"))
    assert not list(parent.glob("V1.3.backup.*"))
