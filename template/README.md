# gwflow-line-count

The example Task counts lines in a UTF-8 text file. `TextInput` holds the input path.
`CountParameters.minimum_length` sets the minimum character count after removing
the line ending. Zero includes blank lines. The Task retains `count.txt` as
`outputs["count"]`. The caller owns file discovery, profiles, and resource limits.

## Install for a workflow

Use the exact Conda command from a published release. The package supplies
a digest-pinned public GHCR image. Set `GWFLOW_IMAGE_CACHE` to an absolute
directory shared by the submission host and workers. A staged SIF passed
as `image=` takes precedence. Development builds require that path.

The [example](example/workflow.py) loads [profile.toml](example/profile.toml).
From the example directory, run `gwflow run --dry-run --details` with your
configured backend. After `gwflow run` and `gwflow wait`, the sample result
in `results/summary/count.txt` should be `2`. For local execution, start
`gwflow -b local workers -n 2 --max-memory 4g` in the same directory first,
and pass `-b local` before each subcommand. Set `WORKFLOW_SIF` to the
absolute path of your image when using a development build.

## Test a checkout

Use x86-64 Linux, Python 3.12, Conda, and native Apptainer. On HPC, run
the fixture inside a compute allocation. Choose scratch space that allows
unprivileged builds and is visible to the workers.

```bash
conda env create -f environment.yml
conda activate gwflow-line-count-dev
scratch=$(mktemp -d)
(cd images/runtime && apptainer build --fakeroot "$scratch/runtime.sif" Apptainer.def)
bash scripts/build-package.sh "$scratch/package"
bash scripts/validate-package.sh "$scratch"/package/*.conda \
  "$scratch/runtime.sif" "$scratch/test" 1.1.0
```

For fast checks in the development environment, run
`PYTHONPATH=src python -m unittest discover -s tests/unit -v`.
CI also checks a fresh Conda installation, cleanup, reuse, and recomputation
when a parameter changes. See [the release guide](docs/releasing.md).

## Change the runtime

All targets share one Apptainer image. The starter has one Conda environment
in [envs/runtime](images/runtime/envs/runtime). Add another when tools need
incompatible dependencies. Each directory under `images/runtime/envs/` maps
to `/opt/conda/envs/<directory>` in the image. Use a lowercase letter followed
by lowercase letters, digits, underscores, or hyphens.

For example, to add a separate environment for jq, create
`images/runtime/envs/json/environment.yml` with these contents.

```yaml
name: json
channels:
  - conda-forge
  - nodefaults
dependencies:
  - jq
```

Generate the explicit SHA-256 lock on x86-64 Linux. Use a fresh prefix each
time you edit an environment. Set `env` to the directory you changed.

```bash
env=images/runtime/envs/json
scratch=$(mktemp -d)
conda env create -p "$scratch/tools" -f "$env/environment.yml"
conda list -p "$scratch/tools" --explicit --sha256 > "$env/conda-linux-64.lock"
```

Review and commit both files. The build copies the entire `envs/` directory
into the public image and installs from the locks. Keep credentials, private
channels, and unrelated files out of this directory.

Use `micromamba run -p` in each target's tracked command. This activates the
chosen environment for the command and its child processes, including any
package activation scripts. The image sets no global default. For example, with
`input.json` staged and `output.json` declared as an output, use

```python
target << "micromamba run -p /opt/conda/envs/json jq -S . input.json > output.json"
```

For a pipeline, run the whole shell under one activation so every stage
uses the same environment. Enable `pipefail` to propagate failures.

```python
import shlex

pipeline = "jq -c '.[]' input.json | jq -s . > output.json"
target << shlex.join(["micromamba", "run", "-p", "/opt/conda/envs/json",
                      "bash", "-euo", "pipefail", "-c", pipeline])
```

Add a probe such as `micromamba run -p /opt/conda/envs/json jq --version` to `%test` in
[Apptainer.def](images/runtime/Apptainer.def). Update the sample probe and
Task if you rename or remove `runtime`.

Rebuild and [test the checkout](#test-a-checkout). CI verifies each embedded
lock and the installed packages in its own prefix. Changing any environment
changes the fingerprint of the shared image.
