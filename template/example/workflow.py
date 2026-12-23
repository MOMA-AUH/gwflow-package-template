# BEGIN IMAGE
import os
# END IMAGE
import tomllib
from pathlib import Path

from gwflow import Workflow
from gwflow_line_count import CountParameters, TextInput, count_lines

profile = tomllib.loads(Path(__file__).with_name("profile.toml").read_text())
gwf = Workflow(defaults={"cores": 1, "memory": "1g", "walltime": "00:10:00"})
gwf.task(
    count_lines(
        text=TextInput("lines.txt"),
        parameters=CountParameters(**profile["count"]),
        # BEGIN IMAGE
        image=os.environ.get("WORKFLOW_SIF"),
        # END IMAGE
    ),
    alias="summary",
    key="example",
    result_dir="summary",
)
