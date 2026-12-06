# HOF-DST V1.3 — Linux x86_64 Installer

## Install

Extract the release archive and run:

```bash
bash packaging/v1.3/install.sh
```

Installation is per-user and does not require root privileges.

Application:
`~/.local/share/hof-dst/V1.3`

Launcher:
`~/.local/bin/hofdst-v1.3`

Uninstaller:
`~/.local/bin/uninstall-hofdst-v1.3`

Kitty is optional. When available, the launcher starts it using
`--config NONE`. Without Kitty, the menu runs in the current terminal.

The existing `hofdst` development shortcut is not modified.

## Runtime dependencies

The installer provisions an application-owned Python environment at
`~/.local/share/hof-dst/V1.3/.venv`. Runtime dependencies are defined in
`requirements-runtime.txt`; the current requirement is PyYAML `>=6.0.4,<7`.

Installation requires Python 3.11 or newer, Python venv support, and
network access to the configured Python package index. Only binary wheels
are accepted. Offline installation requires a separately prepared compatible
wheelhouse and is not provided by the standard installer.

The launcher uses the application-owned environment. System Python packages
and the development environment are not modified. Runtime provisioning is
performed before installation is declared successful; the installer rollback
handler restores a previous managed installation if provisioning fails.

## Uninstall

```bash
~/.local/bin/uninstall-hofdst-v1.3
```

The uninstaller asks for confirmation and removes only the managed V1.3
installation and its launchers. Previous installation backups are retained.

## Maintainer test

From the project root:

```bash
bash packaging/v1.3/test-install.sh
```

The test uses a temporary home directory and removes it afterward.
