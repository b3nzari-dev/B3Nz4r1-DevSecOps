import tempfile
import unittest
from pathlib import Path

from tools.repo_hygiene import scan_tree


class RepoHygieneTests(unittest.TestCase):
    def test_detects_private_key_marker_without_exposing_contents(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "sample.pem").write_text(
                "-----BEGIN " "PRIVATE KEY-----\nplaceholder-material\n", encoding="utf-8"
            )
            findings = scan_tree(root)
            self.assertEqual([(item.path, item.line, item.rule) for item in findings],
                             [("sample.pem", 1, "private-key")])

    def test_detects_common_token_assignment(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "config.env").write_text(
                "API_TOKEN=" "example_value_that_is_long\n", encoding="utf-8"
            )
            findings = scan_tree(root)
            self.assertTrue(any(item.rule == "generic-secret-assignment" for item in findings))

    def test_ignores_git_and_binary_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            git_dir = root / ".git"
            git_dir.mkdir()
            (git_dir / "config").write_text("password=" "example_value_that_is_long", encoding="utf-8")
            (root / "image.png").write_bytes(b"\x00password=example_value_that_is_long")
            self.assertEqual(scan_tree(root), [])


if __name__ == "__main__":
    unittest.main()
