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
