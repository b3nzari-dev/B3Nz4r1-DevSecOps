"""Symlink-resistant, repository-rooted filesystem reads."""
from __future__ import annotations

import os
import stat
from pathlib import Path


def _root_path(root: Path) -> Path:
    return Path(root).resolve(strict=True)


def _relative_path(root: Path, path: Path) -> tuple[str, ...]:
    root = _root_path(root)
    path = Path(path)
    if path.is_absolute():
        try:
            path = path.relative_to(root)
        except ValueError as exc:
            raise ValueError("path is outside the selected root") from exc

    parts = path.parts
    if not parts or any(part in ("", ".", "..") for part in parts):
        raise ValueError("invalid relative path")
    return parts


def _open_root(root: Path) -> int:
    flags = (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    return os.open(_root_path(root), flags)


def _open_beneath(root_fd: int, parts: tuple[str, ...]) -> int:
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    directory = getattr(os, "O_DIRECTORY", 0)
    cloexec = getattr(os, "O_CLOEXEC", 0)

    current_fd = os.dup(root_fd)
    try:
        for part in parts[:-1]:
            next_fd = os.open(
                part, os.O_RDONLY | directory | nofollow | cloexec,
                dir_fd=current_fd,
            )
            os.close(current_fd)
            current_fd = next_fd

        result = os.open(
            parts[-1],
            os.O_RDONLY | nofollow | cloexec | getattr(os, "O_NONBLOCK", 0),
            dir_fd=current_fd,
        )
        return result
    finally:
        os.close(current_fd)


def read_bytes_beneath(root: Path, path: Path, max_bytes: int | None = None) -> bytes:
    """Read a regular file without following symlinks beneath root."""
    if max_bytes is not None and max_bytes < 0:
        raise ValueError("max_bytes must be non-negative")

    parts = _relative_path(root, path)
    root_fd = _open_root(root)
    file_fd = None
    try:
        file_fd = _open_beneath(root_fd, parts)
        info = os.fstat(file_fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("target is not a regular file")
        if max_bytes is not None and info.st_size > max_bytes:
            raise ValueError("file exceeds the inspection size limit")

        chunks = []
        total = 0
        while True:
            amount = 65536
            if max_bytes is not None:
                amount = min(amount, max_bytes + 1 - total)
                if amount <= 0:
                    raise ValueError("file exceeds the inspection size limit")
            chunk = os.read(file_fd, amount)
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
            if max_bytes is not None and total > max_bytes:
                raise ValueError("file exceeds the inspection size limit")
        return b"".join(chunks)
    finally:
        if file_fd is not None:
            os.close(file_fd)
        os.close(root_fd)


def read_text_beneath(
    root: Path,
    path: Path,
    encoding: str = "utf-8",
    max_bytes: int | None = None,
) -> str:
    return read_bytes_beneath(root, path, max_bytes).decode(encoding)


def iter_regular_files(root: Path):
    """Yield regular files without following directory or file symlinks."""
    root = _root_path(root)
    flags = (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_CLOEXEC", 0)
    )
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    root_fd = os.open(root, flags)

    def walk(directory_fd: int, relative: Path):
        try:
            with os.scandir(os.dup(directory_fd)) as entries:
                for entry in entries:
                    name = entry.name
                    child_relative = relative / name
                    try:
                        info = entry.stat(follow_symlinks=False)
                        if stat.S_ISLNK(info.st_mode):
                            continue
                        if stat.S_ISDIR(info.st_mode):
                            child_fd = os.open(
                                name, flags | nofollow, dir_fd=directory_fd
                            )
                            try:
                                yield from walk(child_fd, child_relative)
                            finally:
                                os.close(child_fd)
                        elif stat.S_ISREG(info.st_mode):
                            yield root / child_relative
                    except (OSError, ValueError):
                        # Fail closed for entries that change or cannot be inspected.
                        continue
        except OSError:
            return

    try:
        yield from walk(root_fd, Path())
    finally:
        os.close(root_fd)
