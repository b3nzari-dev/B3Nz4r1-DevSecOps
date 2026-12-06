import json
import tempfile
import unittest
from unittest.mock import patch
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

    def test_handles_malformed_pyproject_dependency_structures(self):
        malformed_manifests = [
            'project = "invalid"',
            '[project]\ndependencies = "invalid"',
            '[project]\noptional-dependencies = "invalid"',
            '[project.optional-dependencies]\ntest = "invalid"',
        ]

        for manifest in malformed_manifests:
            with self.subTest(manifest=manifest):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    (root / "pyproject.toml").write_text(
                        manifest, encoding="utf-8"
                    )

                    inventory = build_inventory(root)

                    self.assertEqual(inventory.dependencies, [])
                    self.assertTrue(inventory.warnings)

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

    def test_reads_node_declared_dependency_groups(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "package.json").write_text(json.dumps({
                "name": "sample",
                "dependencies": {"express": "^4.19.0"},
                "devDependencies": {"vitest": "^2.0.0"},
                "optionalDependencies": {"fsevents": "~2.3.3"},
                "peerDependencies": {"react": ">=18"},
            }), encoding="utf-8")
            inventory = build_inventory(root)
            actual = {(item.name, item.requirement, item.group, item.ecosystem)
                      for item in inventory.dependencies}
            self.assertEqual(actual, {
                ("express", "^4.19.0", "dependencies", "node"),
                ("vitest", "^2.0.0", "devDependencies", "node"),
                ("fsevents", "~2.3.3", "optionalDependencies", "node"),
                ("react", ">=18", "peerDependencies", "node"),
            })

    def test_reads_npm_lockfile_v3_with_scoped_and_nested_packages(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "package-lock.json").write_text(json.dumps({
                "name": "sample",
                "lockfileVersion": 3,
                "packages": {
                    "": {"name": "sample"},
                    "node_modules/express": {"version": "4.19.2"},
                    "node_modules/@scope/tool": {"version": "1.2.3", "dev": True},
                    "node_modules/parent/node_modules/child": {"version": "2.0.0"},
                },
            }), encoding="utf-8")
            inventory = build_inventory(root)
            actual = {(item.name, item.requirement, item.group)
                      for item in inventory.locked_dependencies}
            self.assertEqual(actual, {
                ("express", "4.19.2", "locked"),
                ("@scope/tool", "1.2.3", "dev"),
                ("child", "2.0.0", "locked"),
            })

    def test_reads_npm_lockfile_v2_and_skips_node_modules_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "package-lock.json").write_text(json.dumps({
                "lockfileVersion": 2,
                "packages": {
                    "": {},
                    "node_modules/a": {"version": "1.0.0", "optional": True},
                },
            }), encoding="utf-8")
            modules = root / "node_modules"
            modules.mkdir()
            (modules / "package.json").write_text(
                '{"dependencies":{"must-not-appear":"1.0"}}', encoding="utf-8"
            )
            inventory = build_inventory(root)
            self.assertEqual(
                [(item.name, item.group) for item in inventory.locked_dependencies],
                [("a", "optional")],
            )
            self.assertEqual(inventory.dependencies, [])

    def test_warns_on_unsupported_npm_lockfile_version(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "package-lock.json").write_text(
                '{"lockfileVersion":1,"dependencies":{}}', encoding="utf-8"
            )
            inventory = build_inventory(root)
            self.assertEqual(inventory.locked_dependencies, [])
            self.assertTrue(any("supported versions are 2 and 3" in item
                                for item in inventory.warnings))

    def test_warns_on_malformed_node_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "package.json").write_text("{not json", encoding="utf-8")
            inventory = build_inventory(root)
            self.assertEqual(inventory.dependencies, [])
            self.assertTrue(any("could not parse JSON" in item
                                for item in inventory.warnings))


    def test_requires_integer_npm_lockfile_version(self):
        for version in (True, 2.0, "2"):
            with self.subTest(version=version), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / "package-lock.json").write_text(json.dumps({
                    "lockfileVersion": version,
                    "packages": {"node_modules/a": {"version": "1.0.0"}},
                }), encoding="utf-8")
                inventory = build_inventory(root)
                self.assertEqual(inventory.locked_dependencies, [])
                self.assertTrue(any("unsupported or missing" in w for w in inventory.warnings))

    def test_warns_on_invalid_package_metadata_and_version(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "package-lock.json").write_text(json.dumps({
                "lockfileVersion": 3,
                "packages": {
                    "node_modules/good": {"version": "1.0.0"},
                    "node_modules/bad": [],
                    "node_modules/blank": {"version": "  "},
                    "node_modules/bad-name": {
                        "name": "Invalid Name", "version": "1.0.0"
                    },
                },
            }), encoding="utf-8")
            inventory = build_inventory(root)
            self.assertEqual([(d.name, d.requirement) for d in inventory.locked_dependencies],
                             [("good", "1.0.0")])
            self.assertTrue(any("invalid package metadata" in w for w in inventory.warnings))
            self.assertTrue(any("invalid package name metadata" in w for w in inventory.warnings))
            self.assertTrue(any("no valid version" in w for w in inventory.warnings))

    def test_reports_workspace_link_target_without_resolving(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "package-lock.json").write_text(json.dumps({
                "lockfileVersion": 3,
                "packages": {"node_modules/workspace-lib": {
                    "resolved": "packages/workspace-lib", "link": True}},
            }), encoding="utf-8")
            inventory = build_inventory(root)
            self.assertEqual(inventory.locked_dependencies, [])
            self.assertTrue(any("workspace/link entry not resolved" in w
                                and "packages/workspace-lib" in w for w in inventory.warnings))

    def test_identifies_npm_alias_from_lockfile_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "package.json").write_text(json.dumps({
                "dependencies": {"my-alias": "npm:real-package@^1.2.0"},
            }), encoding="utf-8")
            (root / "package-lock.json").write_text(json.dumps({
                "lockfileVersion": 3,
                "packages": {"node_modules/my-alias": {
                    "name": "real-package", "version": "1.2.3"}},
            }), encoding="utf-8")
            inventory = build_inventory(root)
            self.assertEqual([(d.name, d.requirement) for d in inventory.locked_dependencies],
                             [("real-package", "1.2.3")])
            self.assertTrue(any("possible npm alias" in w for w in inventory.warnings))
            self.assertTrue(any("npm alias declaration" in w for w in inventory.warnings))

    def test_rejects_malformed_package_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "package-lock.json").write_text(json.dumps({
                "lockfileVersion": 3,
                "packages": {
                    "node_modules/@scope": {"version": "1.0.0"},
                    "node_modules/../escape": {"version": "1.0.0"},
                    "junk/node_modules/foo": {"version": "1.0.0"},
                    "node_modules/invalid name": {"version": "1.0.0"},
                    "node_modules/@scope/invalid name": {"version": "1.0.0"},
                    "node_modules/.hidden": {"version": "1.0.0"},
                    "node_modules/_hidden": {"version": "1.0.0"},
                    "node_modules/InvalidName": {"version": "1.0.0"},
                    "node_modules/foo/bar/node_modules/baz": {"version": "1.0.0"},
                    "node_modules/foo/../node_modules/bar": {"version": "1.0.0"},
                    "node_modules/foo/./node_modules/bar": {"version": "1.0.0"},
                    "node_modules/foo//node_modules/bar": {"version": "1.0.0"},
                    "node_modules/@/tool": {"version": "1.0.0"},
                    "node_modules/parent/node_modules/child": {
                        "version": "3.0.0"
                    },
                    "node_modules/@scope/tool": {"version": "2.0.0"},
                },
            }), encoding="utf-8")
            inventory = build_inventory(root)
            self.assertEqual(
                [(d.name, d.requirement) for d in inventory.locked_dependencies],
                [
                    ("@scope/tool", "2.0.0"),
                    ("child", "3.0.0"),
                ],
            )
            self.assertGreaterEqual(sum("unsupported package path" in w
                                        for w in inventory.warnings), 2)

    def test_preserves_combined_npm_dependency_flags(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "package-lock.json").write_text(json.dumps({
                "lockfileVersion": 3,
                "packages": {
                    "node_modules/combined": {
                        "version": "1.0.0",
                        "dev": True,
                        "optional": True,
                        "devOptional": True,
                    },
                },
            }), encoding="utf-8")

            inventory = build_inventory(root)

            self.assertEqual(len(inventory.locked_dependencies), 1)
            self.assertEqual(
                inventory.locked_dependencies[0].group,
                "dev,optional,devOptional",
            )

    def test_invalid_path_is_not_relevant_to_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inventory = build_inventory(root)
            self.assertEqual(inventory.dependencies, [])
            self.assertEqual(inventory.locked_dependencies, [])
            self.assertEqual(inventory.warnings, [])


if __name__ == "__main__":
    unittest.main()



    def test_reports_optional_kitty_tools_when_available(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            paths = {
                "kitty": "/usr/bin/kitty",
                "kitten": "/usr/bin/kitten",
            }
            with patch(
                "tools.dependency_inventory.shutil.which",
                side_effect=lambda name: paths.get(name),
            ):
                inventory = build_inventory(root)

            actual = {
                item.name: (item.available, item.path)
                for item in inventory.optional_tools
            }
            self.assertEqual(actual, {
                "kitty": (True, "/usr/bin/kitty"),
                "kitten": (True, "/usr/bin/kitten"),
            })
            self.assertEqual(inventory.dependencies, [])


    def test_reports_optional_kitty_tools_when_unavailable(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch(
                "tools.dependency_inventory.shutil.which",
                return_value=None,
            ):
                inventory = build_inventory(root)

            actual = {
                item.name: (item.available, item.path)
                for item in inventory.optional_tools
            }
            self.assertEqual(actual, {
                "kitty": (False, None),
                "kitten": (False, None),
            })
            self.assertEqual(inventory.dependencies, [])
