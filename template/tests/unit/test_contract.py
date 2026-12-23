"""Shared package conventions that should survive replacing the sample Task."""

# BEGIN IMAGE
import json
# END IMAGE
import re
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class PackageContract(unittest.TestCase):
    def test_package_layout_and_identity(self):
        metadata = tomllib.loads((ROOT / "pyproject.toml").read_text())
        name = metadata["project"]["name"]
        self.assertEqual(name, "gwflow-line-count")
        module = name.replace("-", "_")
        # BEGIN IMAGE
        self.assertIn("image-manifest.json", metadata["tool"]["setuptools"]["package-data"][module])
        # END IMAGE
        for path in (
            "README.md", "LICENSE", "environment.yml", "conda-recipe/meta.yaml",
            "docs/releasing.md", "example/workflow.py", "tests/integration/run_local.py",
            # BEGIN IMAGE
            "images/runtime/Apptainer.def",
            # END IMAGE
            ".github/dependabot.yml",
            *(f"src/{module}/{part}.py" for part in ("__init__", "inputs", "parameters", "resources")),
        ):
            with self.subTest(path=path):
                self.assertTrue((ROOT / path).read_bytes().strip())
        # BEGIN IMAGE
        self.assertEqual(json.loads((ROOT / "src" / module / "image-manifest.json").read_text()), {})
        # END IMAGE
        self.assertIn("noarch: python", (ROOT / "conda-recipe/meta.yaml").read_text())

    def test_workflows(self):
        workflows = ROOT / ".github/workflows"
        ci = (workflows / "ci.yml").read_text()
        self.assertIn("  gwflow-ci:\n    if: always()", ci)
        self.assertIn("  pull_request:\n", ci)
        self.assertNotIn("pull_request_target:", ci)
        self.assertNotIn("secrets.", ci)
        self.assertNotIn(": write", ci)
        self.assertNotRegex(ci, r"(?m)^\s+(paths|paths-ignore):")
        self.assertIn("environment: anaconda-release", (workflows / "release.yml").read_text())
        for file in (ROOT / ".github").rglob("*.y*ml"):
            for action in re.findall(r"(?m)^\s*(?:- )?uses: (\S+)", file.read_text()):
                if not action.startswith("./"):
                    self.assertRegex(action, r"@[0-9a-f]{40}$")
