import argparse
import base64
import io
import json
import re
import subprocess
import sys
import tempfile
import tomllib
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import github
import new


class RenderTests(unittest.TestCase):
    def test_variant_directives(self):
        source = "common\n# BEGIN IMAGE\nimage\n# END IMAGE\n  # NO IMAGE host\n"
        self.assertEqual(new.select_variant(source, False), "common\nimage\n")
        self.assertEqual(new.select_variant(source, True), "common\n  host\n")
        for invalid in ("# END IMAGE", "# BEGIN IMAGE", "# BEGIN IMAGE\n# BEGIN IMAGE",
                        "# BEGIN IMAGE\n# NO IMAGE host\n# END IMAGE"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                new.select_variant(invalid, True)

    def test_names_and_existing_destination(self):
        for name in ("gwflow", "../other", "gwflow-", "gwflow-A", "gwflow--a", "gwflow-a/b"):
            with self.subTest(name=name), self.assertRaises(argparse.ArgumentTypeError):
                new.package_name(name)
        with tempfile.TemporaryDirectory() as parent:
            dest = new.render("gwflow-qc-2", Path(parent))
            with self.assertRaises(FileExistsError):
                new.render(dest.name, Path(parent))
            project = tomllib.loads((dest / "pyproject.toml").read_text())["project"]
            self.assertEqual(project["name"], dest.name)
            self.assertEqual(json.loads((dest / "src/gwflow_qc_2/image-manifest.json").read_text()), {})
            self.assertTrue((dest / "docs/releases" / f"v{project['version']}.md").is_file())
            envs = dest / "images/runtime/envs"
            self.assertEqual(list(envs.iterdir()), [envs / "runtime"])
            for filename in ("environment.yml", "conda-linux-64.lock"):
                self.assertTrue((envs / "runtime" / filename).read_bytes().strip())
            for path in dest.rglob("*"):
                if not path.is_file():
                    continue
                text = path.read_text()
                self.assertNotRegex(text, r"(BEGIN|END|NO) IMAGE", path)
                self.assertNotIn(new.SAMPLE, text, path)
                self.assertNotIn("gwflow_line_count", text, path)
                if path.suffix == ".py":
                    compile(text, str(path), "exec")
            self.assertIn("moma-auh/gwflow-qc-2", (dest / "scripts/runtime_image.py").read_text())

    def test_no_image_cli(self):
        with tempfile.TemporaryDirectory() as parent:
            dest = Path(parent) / "gwflow-host-test"
            subprocess.run([sys.executable, new.__file__, dest.name, "--no-image", "--parent", parent],
                           check=True)
            self.assertFalse((dest / "images").exists())
            for path in dest.rglob("*"):
                if not path.is_file():
                    continue
                text = path.read_text()
                self.assertNotRegex(text, r"(BEGIN|END|NO) IMAGE", path)
                self.assertNotRegex(str(path.relative_to(dest)), r"image|apptainer")
                self.assertNotRegex(text, r"(?i)apptainer|ghcr|runtime_image|image-manifest|[.]sif|"
                                          r"packages: (read|write)|upload-image|IMAGE_REF|SIF_SHA|FINGERPRINT", path)
                self.assertNotIn(new.SAMPLE, text, path)
                self.assertNotIn("gwflow_line_count", text, path)
                if path.suffix == ".py":
                    compile(text, str(path), "exec")
            ci = (dest / ".github/workflows/ci.yml").read_text()
            release = (dest / ".github/workflows/release.yml").read_text()
            self.assertIn('test "$QUALIFICATION" = success', ci)
            self.assertIn("scripts/validate-package.sh", ci)
            self.assertIn("scripts/release.py guard", release)
            self.assertIn("build-package:\n    needs: authorize", release)
            self.assertIn("environment: anaconda-release", release)
            self.assertIn("scripts/release.py publish-conda", release)
            self.assertIn("scripts/release.py publish-notes", release)
            self.assertEqual(release.count("scripts/validate-package.sh"), 2)
            subprocess.run([sys.executable, "-m", "unittest", "test_contract"],
                           cwd=dest / "tests/unit", check=True)
            with self.assertRaises(FileExistsError):
                new.render(dest.name, Path(parent), no_image=True)

    def test_generated_package_qualifies_public_hits_and_first_builds(self):
        with tempfile.TemporaryDirectory() as parent:
            dest = new.render("gwflow-new-package", Path(parent))
            ci = (dest / ".github/workflows/ci.yml").read_text()
            self.assertIn('runtime_image.py ci "$RUNNER_TEMP/image"', ci)
            self.assertNotIn("packages:", ci)
            self.assertNotIn("secrets.", ci)
            self.assertNotIn("runtime_image.py publish", ci)
            release = (dest / ".github/workflows/release.yml").read_text()
            self.assertIn("needs: upload-image", release)
            self.assertIn("scripts/runtime_image.py publish", release)
            self.assertIn("environment: anaconda-release", release)
            # Run the rendered tests in isolation, without importing the sample's scripts.
            subprocess.run([sys.executable, "-m", "unittest", "-v", "test_runtime_image"],
                           cwd=dest / "tests/unit", check=True)

    def test_required_check_and_actions_are_consistent(self):
        ci = (new.TEMPLATE / ".github/workflows/ci.yml").read_text()
        self.assertIn("  gwflow-ci:\n    if: always()", ci)
        self.assertIn('test "$QUALIFICATION" = success', ci)
        self.assertIn('job["name"] == "gwflow-ci"', (new.TEMPLATE / "scripts/release.py").read_text())
        self.assertIn('"context": "gwflow-ci"', (github.POLICY / "branch.json").read_text())
        for file in (new.TEMPLATE / ".github").rglob("*.yml"):
            for uses in re.findall(r"uses: (\S+)", file.read_text()):
                if not uses.startswith("./"):
                    self.assertRegex(uses, r"@[0-9a-f]{40}$")


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.writes = []
        self.remote = {
            "": {"default_branch": "master", **github.policy("repository")},
            "topics": {"names": []},
            "actions/permissions": {"enabled": True},
            "actions/permissions/workflow": github.policy("workflow"),
            "rulesets?includes_parents=false&per_page=100": [],
            "environments?per_page=100": {"total_count": 0, "environments": []},
            "contents/.github/workflows/ci.yml": {"content": base64.b64encode(
                (new.TEMPLATE / ".github/workflows/ci.yml").read_bytes())},
        }
        api = patch.object(github, "api", side_effect=self.api)
        api.start()
        self.addCleanup(api.stop)

    def api(self, repo, path="", method="GET", body=None):
        if method == "GET":
            return self.remote[path]
        self.writes.append((method, path))
        if path == "rulesets":
            rules = self.remote["rulesets?includes_parents=false&per_page=100"]
            ident = len(rules) + 1
            rules.append(dict(id=ident, target=body["target"]))
            self.remote[f"rulesets/{ident}"] = body
        elif path == github.ENV:
            self.remote["environments?per_page=100"] = {
                "total_count": 1, "environments": [dict(body, name="anaconda-release")]}
        elif path == github.DEPLOYMENTS:
            self.remote[path] = {"total_count": 1, "branch_policies": [body]}
        else:
            self.remote[path].update(body)

    def audit(self, apply=False):
        with redirect_stdout(io.StringIO()):
            return github.run("gwflow-example", apply)

    def test_default_is_read_only_and_apply_is_repeatable(self):
        self.remote[""]["allow_merge_commit"] = True
        self.remote["actions/permissions/workflow"]["default_workflow_permissions"] = "write"
        self.assertEqual(self.audit(), 1)
        self.assertFalse(self.writes)
        self.assertEqual(self.audit(True), 0)
        self.assertEqual(self.remote["topics"]["names"], ["gwflow"])
        self.assertEqual(len(self.writes), 7)
        self.writes.clear()
        self.assertEqual(self.audit(True), 0)
        self.assertFalse(self.writes)

    def test_missing_topic_is_reported_and_package_topics_are_preserved(self):
        self.assertEqual(self.audit(True), 0)
        self.writes.clear()
        self.remote["topics"]["names"] = ["bioinformatics"]
        self.assertEqual(self.audit(), 1)
        self.assertFalse(self.writes)
        self.assertEqual(self.audit(True), 0)
        self.assertEqual(self.writes, [("PUT", "topics")])
        self.assertCountEqual(self.remote["topics"]["names"], ["bioinformatics", "gwflow"])
        self.writes.clear()
        self.assertEqual(self.audit(True), 0)
        self.assertFalse(self.writes)

    def test_missing_check_blocks_all_writes(self):
        self.remote["contents/.github/workflows/ci.yml"]["content"] = base64.b64encode(b"  other-ci:")
        self.assertEqual(self.audit(True), 2)
        self.assertFalse(self.writes)

    def test_no_overwriting_existing_protections(self):
        self.assertEqual(self.audit(True), 0)
        self.writes.clear()
        self.remote["rulesets/1"]["bypass_actors"] = [{"actor_type": "Team"}]
        self.remote[github.DEPLOYMENTS]["branch_policies"][0]["type"] = "branch"
        self.assertEqual(self.audit(True), 2)
        self.assertFalse(self.writes)

    def test_stricter_policy_and_stale_or_unbound_checks(self):
        actual = github.policy("branch")
        expected = github.policy("branch")
        rules = {row["type"]: row.get("parameters") for row in actual["rules"]}
        rules["pull_request"]["required_approving_review_count"] = 1
        self.assertTrue(github.protects(actual, expected))
        checks = rules["required_status_checks"]
        checks["strict_required_status_checks_policy"] = False
        self.assertFalse(github.protects(actual, expected))
        checks["strict_required_status_checks_policy"] = True
        checks["required_status_checks"][0].pop("integration_id")
        self.assertFalse(github.protects(actual, expected))
