import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from gwflow_line_count import CountParameters, Resources, TextInput, count_lines


def build(minimum=1, **options):
    return count_lines(text=TextInput("a file.txt"), parameters=CountParameters(minimum),
                       **({"image": "/local/example.sif"} | options))


class CountTests(unittest.TestCase):
    def test_validate_before_submission(self):
        for value in (True, -1, 0.1, "2"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                build(value)
        with self.assertRaises(ValueError):
            build(image="relative.sif")
        with self.assertRaises(ValueError):
            TextInput("")

    def test_staged_input_and_result(self):
        task = build()
        target = task.targets["count"]
        self.assertEqual(str(target.image), "/local/example.sif")
        self.assertEqual(set(target.stage_as), {"input.txt"})
        self.assertEqual(set(task.retained), {"count"})
        with tempfile.TemporaryDirectory() as work:
            Path(work, "input.txt").write_text("a\r\n\r\ncafé", encoding="utf-8")
            for minimum, expected in ((0, 3), (1, 2), (2, 1), (5, 0)):
                spec = build(minimum).targets["count"].spec
                launch = "micromamba run -p /opt/conda/envs/runtime python "
                self.assertTrue(spec.startswith(launch), spec)
                args = spec.removeprefix(launch)
                # Exercise the same arguments outside Apptainer for the offline test.
                subprocess.run(["bash", "-ec", f"{shlex.quote(sys.executable)} {args}"], cwd=work, check=True)
                self.assertEqual(Path(work, "count.txt").read_text(), f"{expected}\n")

    def test_only_analysis_changes_the_command(self):
        spec = build().targets["count"].spec
        self.assertNotEqual(spec, build(2).targets["count"].spec)
        self.assertEqual(spec, build(resources=Resources(memory="2g")).targets["count"].spec)
