import tempfile
import unittest
from pathlib import Path

from tools.workflow_audit import audit_workflow, audit_tree


class WorkflowAuditTests(unittest.TestCase):
    def audit(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "workflow.yml"
            path.write_text(content, encoding="utf-8")
            return audit_workflow(path)

    def rules(self, findings):
        return {finding.rule_id for finding in findings}

    def test_missing_permissions(self):
        self.assertIn(
            "WFA007",
            self.rules(self.audit("name: test\njobs: {}\n"))
        )

    def test_write_all_permissions(self):
        findings = self.audit("permissions: write-all\njobs: {}\n")
        self.assertIn("WFA001", self.rules(findings))

    def test_job_write_permissions(self):
        findings = self.audit(
            "permissions:\n  contents: read\njobs:\n"
            "  build:\n    permissions:\n      contents: write\n"
        )
        self.assertIn("WFA002", self.rules(findings))

    def test_comment_does_not_trigger(self):
        findings = self.audit(
            "# pull_request_target:\n"
            "permissions:\n  contents: read\n"
        )
        self.assertNotIn("WFA003", self.rules(findings))

    def test_pull_request_target_trigger(self):
        findings = self.audit("on:\n  pull_request_target:\njobs: {}\n")
        self.assertIn("WFA003", self.rules(findings))

    def test_full_sha_is_accepted(self):
        content = (
            "permissions:\n  contents: read\njobs:\n  test:\n"
            "    steps:\n      - uses: actions/checkout@"
            + "a" * 40 + "\n"
            "        with:\n          persist-credentials: false\n"
        )
        findings = self.audit(content)
        self.assertNotIn("WFA005", self.rules(findings))
        self.assertNotIn("WFA006", self.rules(findings))

    def test_tag_reference_is_reported(self):
        findings = self.audit(
            "permissions:\n  contents: read\njobs:\n  test:\n"
            "    steps:\n      - uses: actions/checkout@v4\n"
        )
        self.assertIn("WFA005", self.rules(findings))
        self.assertIn("WFA006", self.rules(findings))

    def test_multiline_action_reference_and_checkout_credentials(self):
        findings = self.audit("""permissions:
  contents: read
jobs:
  test:
    steps:
      - name: Checkout
        uses: actions/checkout@v4
        with:
          persist-credentials: false
""")
        self.assertIn("WFA005", self.rules(findings))
        self.assertNotIn("WFA006", self.rules(findings))

    def test_multiline_checkout_default_credentials(self):
        findings = self.audit("""permissions:
  contents: read
jobs:
  test:
    steps:
      - name: Checkout
        uses: actions/checkout@v4
        with:
          fetch-depth: 0
""")
        self.assertIn("WFA006", self.rules(findings))

    def test_untrusted_run_expression(self):
        findings = self.audit(
            "permissions:\n  contents: read\njobs:\n  test:\n"
            "    steps:\n      - run: echo ${{ github.event.issue.title }}\n"
        )
        self.assertIn("WFA004", self.rules(findings))


    def test_scalar_untrusted_ref_expressions(self):
        for expression in ("github.head_ref", "github.base_ref"):
            with self.subTest(expression=expression):
                findings = self.audit(
                    "permissions:\n  contents: read\njobs:\n"
                    "  test:\n    steps:\n"
                    f"      - run: echo ${{{{ {expression} }}}}\n"
                )
                self.assertIn("WFA004", self.rules(findings))

    def test_secret_run_expression(self):
        findings = self.audit(
            "permissions:\n  contents: read\njobs:\n  test:\n"
            "    steps:\n      - run: echo ${{ secrets.DEPLOY_KEY }}\n"
        )
        self.assertIn("WFA009", self.rules(findings))

    def test_tree_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workflows = root / ".github" / "workflows"
            workflows.mkdir(parents=True)
            (workflows / "ci.yml").write_text(
                "on:\n  pull_request_target:\n", encoding="utf-8"
            )
            (root / "other.yml").write_text(
                "on:\n  pull_request_target:\n", encoding="utf-8"
            )
            findings = audit_tree(root)
            self.assertTrue(findings)
            self.assertTrue(all(
                item.path.startswith(".github/workflows/")
                for item in findings
            ))


    def test_docker_action_without_digest_is_reported(self):
        findings = self.audit(
            "permissions:\n  contents: read\njobs:\n  test:\n"
            "    steps:\n      - uses: docker://alpine:3.20\n"
        )
        self.assertIn("WFA005", self.rules(findings))

    def test_docker_action_with_digest_is_accepted(self):
        findings = self.audit(
            "permissions:\n  contents: read\njobs:\n  test:\n"
            "    steps:\n      - uses: docker://alpine@sha256:"
            + "a" * 64 + "\n"
        )
        self.assertNotIn("WFA005", self.rules(findings))

    def test_action_without_version_is_reported(self):
        findings = self.audit(
            "permissions:\n  contents: read\njobs:\n  test:\n"
            "    steps:\n      - uses: actions/checkout\n"
        )
        self.assertIn("WFA008", self.rules(findings))

    def test_checkout_settings_do_not_leak_between_steps(self):
        findings = self.audit("""permissions:
  contents: read
jobs:
  test:
    steps:
      - name: Checkout
        uses: actions/checkout@v4
      - name: Later step
        run: echo test
        with:
          persist-credentials: false
""")
        self.assertIn("WFA006", self.rules(findings))

    def test_multiline_run_expression_is_detected(self):
        findings = self.audit("""permissions:
  contents: read
jobs:
  test:
    steps:
      - name: Unsafe shell
        run: |
          echo "Title: ${{ github.event.pull_request.title }}"
""")
        self.assertIn("WFA004", self.rules(findings))

    def test_comment_does_not_create_action_finding(self):
        findings = self.audit("""permissions:
  contents: read
jobs:
  test:
    steps:
      # - uses: actions/checkout@v4
      - run: echo safe
""")
        self.assertNotIn("WFA005", self.rules(findings))
        self.assertNotIn("WFA006", self.rules(findings))

    def test_oversized_workflow_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "workflow.yml"
            path.write_bytes(b"#" * (1_048_576 + 1))
            findings = audit_workflow(path)
        self.assertIn("WFA000", self.rules(findings))


    def test_quoted_inline_write_permission_is_reported(self):
        findings = self.audit(
            '''permissions: {'contents': 'write'}\njobs: {}\n'''
        )
        self.assertIn("WFA002", self.rules(findings))

    def test_checkout_configuration_does_not_leak_from_next_step(self):
        findings = self.audit("""permissions:
  contents: read
jobs:
  test:
    steps:
      - uses: actions/checkout@v4
      - name: Another step
        with:
          persist-credentials: false
""")
        self.assertIn("WFA006", self.rules(findings))

    def test_run_block_does_not_absorb_sibling_env(self):
        findings = self.audit("""permissions:
  contents: read
jobs:
  test:
    steps:
      - run: |
          echo safe
        env:
          TITLE: ${{ github.event.issue.title }}
""")
        self.assertNotIn("WFA004", self.rules(findings))


    def test_quoted_write_all_permissions_are_reported(self):
        for value in ('"write-all"', "'write-all'"):
            with self.subTest(value=value):
                findings = self.audit(
                    f"permissions: {value}\njobs: {{}}\n"
                )
                self.assertIn("WFA001", self.rules(findings))

    def test_malformed_docker_digests_are_reported(self):
        invalid = (
            "docker://alpine@sha256:not-a-digest",
            "docker://alpine@sha256:" + "a" * 63,
            "docker://alpine@sha256:" + "g" * 64,
        )
        for reference in invalid:
            with self.subTest(reference=reference):
                findings = self.audit(
                    "permissions:\n  contents: read\njobs:\n"
                    "  test:\n    steps:\n"
                    f"      - uses: {reference}\n"
                )
                self.assertIn("WFA005", self.rules(findings))


if __name__ == "__main__":
    unittest.main()
