# gwflow-line-count

The example Task counts lines in a UTF-8 text file. `TextInput` holds the input path.
`CountParameters.minimum_length` sets the minimum character count after removing
the line ending. Zero includes blank lines. The Task retains `count.txt` as
`outputs["count"]`. The caller owns file discovery, profiles, and resource limits.

## Install for a workflow

Use the exact Conda command from a published release. The package supplies
a digest-pinned private GHCR image. Request read access to the private GHCR image. On the submission host, run
`apptainer registry login --username YOUR_GITHUB_LOGIN docker://ghcr.io`.
Enter a classic GitHub token with `read:packages` at the password prompt.
Apptainer saves credentials locally in plain text. Protect the credentials file.

Set `GWFLOW_IMAGE_CACHE` to an absolute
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

Keep tools in [the image environment](images/runtime/environment.yml) and
add version or behavior probes to `%test` in the definition. Regenerate
the explicit SHA-256 lock on x86-64 Linux with a fresh prefix, review the
diff, then rebuild and retest. Never commit credentials or local channels.

```bash
scratch=$(mktemp -d)
conda env create -p "$scratch/tools" -f images/runtime/environment.yml
conda list -p "$scratch/tools" --explicit --sha256 > images/runtime/conda-linux-64.lock
```
