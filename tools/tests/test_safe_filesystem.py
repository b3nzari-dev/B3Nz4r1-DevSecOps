import os
from pathlib import Path

import pytest

from tools.safe_fs import (
    iter_regular_files,
    read_bytes_beneath,
    read_text_beneath,
)


def test_regular_nested_file_is_discovered_and_read(tmp_path):
    root = tmp_path / "repo"
    nested = root / "nested"
    nested.mkdir(parents=True)
    target = nested / "manifest.txt"
    target.write_text("safe content", encoding="utf-8")

    discovered = list(iter_regular_files(root))

    assert discovered == [target]
    assert read_text_beneath(root, target) == "safe content"


def test_symlinked_file_is_not_discovered_or_read(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("external secret", encoding="utf-8")
    link = root / "linked.txt"
    link.symlink_to(outside)

    assert list(iter_regular_files(root)) == []
    with pytest.raises(OSError):
        read_bytes_beneath(root, link)


def test_symlinked_directory_is_not_traversed(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "manifest.txt").write_text("external", encoding="utf-8")
    (root / "linked-dir").symlink_to(outside, target_is_directory=True)

    assert list(iter_regular_files(root)) == []


def test_parent_escape_is_rejected(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("external", encoding="utf-8")

    with pytest.raises(ValueError):
        read_bytes_beneath(root, outside)


def test_dotdot_escape_is_rejected(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("external", encoding="utf-8")

    with pytest.raises(ValueError):
        read_bytes_beneath(root, Path("../outside.txt"))


def test_size_limit_is_enforced(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    target = root / "large.txt"
    target.write_text("123456", encoding="utf-8")

    with pytest.raises(ValueError):
        read_bytes_beneath(root, target, max_bytes=5)

def test_workflow_discovery_rejects_symlinked_github_directory(tmp_path):
    from tools.workflow_audit import discover_workflows

    root = tmp_path / "repo"
    root.mkdir()
    outside = tmp_path / "outside"
    workflows = outside / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "external.yml").write_text("name: external", encoding="utf-8")
    (root / ".github").symlink_to(outside, target_is_directory=True)

    assert discover_workflows(root) == []


def test_workflow_discovery_rejects_symlinked_workflows_directory(tmp_path):
    from tools.workflow_audit import discover_workflows

    root = tmp_path / "repo"
    github = root / ".github"
    github.mkdir(parents=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "external.yml").write_text("name: external", encoding="utf-8")
    (github / "workflows").symlink_to(outside, target_is_directory=True)

    assert discover_workflows(root) == []



def test_fifo_is_rejected_without_blocking(tmp_path):
    if not hasattr(os, "mkfifo"):
        pytest.skip("Named pipes are not supported on this platform")

    root = tmp_path / "repo"
    root.mkdir()
    fifo = root / "pipe"
    os.mkfifo(fifo)

    with pytest.raises(ValueError, match="regular file"):
        read_bytes_beneath(root, fifo)
