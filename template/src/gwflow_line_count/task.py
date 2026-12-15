import json
import shlex
from importlib.resources import files
from pathlib import Path

from gwflow import Task, task_template

from .inputs import TextInput
from .parameters import CountParameters
from .resources import Resources


def _image(path):
    if path is not None:
        path = Path(path)
        if not path.is_absolute() or not path.name:
            raise ValueError("image must be an absolute path to a staged SIF")
        return path
    manifest = json.loads(files(__package__).joinpath("image-manifest.json").read_text())
    if not manifest:
        raise ValueError("This build has no published image. Pass image= with an absolute SIF path.")
    return manifest["runtime"]["registry_ref"]


@task_template
def count_lines(
    *,
    text: TextInput,
    parameters: CountParameters,
    resources: Resources = Resources(),
    image: str | Path | None = None,
) -> Task:
    """Retain the number of UTF-8 lines meeting the requested length."""
    if not isinstance(text, TextInput) or not isinstance(parameters, CountParameters):
        raise TypeError("Expected TextInput and CountParameters")
    if not isinstance(resources, Resources):
        raise TypeError("Expected Resources")
    task = Task(inputs=[text.path])
    target = task.target(
        "count",
        inputs=[text.path],
        stage_as={"input.txt": text.path},
        outputs=["count.txt"],
        cores=1,
        memory=resources.memory,
        walltime=resources.walltime,
        image=_image(image),
    )
    # Include the computation and its effective arguments in the tracked command.
    program = (
        "import sys\n"
        "minimum = int(sys.argv[1])\n"
        "with open('input.txt', encoding='utf-8') as lines:\n"
        "    print(sum(len(line.rstrip('\\n')) >= minimum for line in lines))"
    )
    command = ["micromamba", "run", "-p", "/opt/conda/envs/runtime",
               "python", "-Ic", program, str(parameters.minimum_length)]
    target << shlex.join(command) + " > count.txt"
    task.retain("count", source=target.output("count.txt"), path="count.txt")
    return task
