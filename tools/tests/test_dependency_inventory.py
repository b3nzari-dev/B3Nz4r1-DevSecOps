import tempfile
import unittest
from pathlib import Path

from tools.dependency_inventory import build_inventory


class DependencyInventoryTests(unittest.TestCase):
    def test_reads_requirements_constraints_and_markers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "requirements.txt").write_text(
                "# application dependencies\nrequests>=2.31\n"
                "uvicorn[standard]==0.30.0; python_version >= '3.10'\n",
                encoding="utf-8",
            )
            inventory = build_inventory(root)
            self.assertEqual(
                [(item.name, item.requirement) for item in inventory.dependencies],
                [("requests", ">=2.31"), ("uvicorn", "==0.30.0")],
            )
            self.assertEqual(inventory.dependencies[1].marker, "python_version >= '3.10'")

    def test_reads_pyproject_base_and_optional_dependencies(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "pyproject.toml").write_text(
                '[project]\nname = "sample"\ndependencies = ["httpx>=0.27"]\n'
                '[project.optional-dependencies]\ntest = ["pytest>=8"]\n',
                encoding="utf-8",
            )
            inventory = build_inventory(root)
            self.assertEqual(
                [(item.name, item.group) for item in inventory.dependencies],
                [("pytest", "optional-dependencies.test"), ("httpx", "project.dependencies")],
            )

    def test_does_not_follow_requirement_includes_or_scan_venv(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "requirements.txt").write_text(
                "-r nested.txt\ngit+https://example.invalid/repo.git#egg=sample\n",
                encoding="utf-8",
            )
            (root / "nested.txt").write_text("included-package==1.0\n", encoding="utf-8")
            venv = root / ".venv"
            venv.mkdir()
            (venv / "requirements.txt").write_text("ignored-package==1.0\n", encoding="utf-8")
            inventory = build_inventory(root)
            self.assertEqual(inventory.dependencies, [])
            self.assertTrue(any("not followed" in warning for warning in inventory.warnings))

    def test_invalid_path_is_not_relevant_to_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inventory = build_inventory(root)
            self.assertEqual(inventory.dependencies, [])
            self.assertEqual(inventory.warnings, [])


if __name__ == "__main__":
    unittest.main()
