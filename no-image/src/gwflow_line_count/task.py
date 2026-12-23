import shlex

from gwflow import Task, shell, task_template

from .inputs import TextInput
from .parameters import CountParameters
from .resources import Resources


@task_template
def count_lines(
    *,
    text: TextInput,
    parameters: CountParameters,
    resources: Resources = Resources(),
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
        outputs=["count.txt"],
        cores=1,
        memory=resources.memory,
        walltime=resources.walltime,
    )
    # Include the computation and its effective arguments in the tracked command.
    program = (
        "import sys\n"
        "minimum = int(sys.argv[1])\n"
        "with open(sys.argv[2], encoding='utf-8') as lines:\n"
        "    print(sum(len(line.rstrip('\\n')) >= minimum for line in lines))"
    )
    command = shlex.join(["python", "-Ic", program, str(parameters.minimum_length)])
    target << shell(command + " {source} > count.txt", source=text.path)
    task.retain("count", source=target.output("count.txt"), path="count.txt")
    return task
