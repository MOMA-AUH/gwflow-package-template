# gwflow-line-count

This example runs directly on the worker with Python 3.12.

The example Task counts lines in a UTF-8 text file. `TextInput` holds the input path.
`CountParameters.minimum_length` sets the minimum character count after removing
the line ending. Zero includes blank lines. The Task retains `count.txt` as
`outputs["count"]`. The caller owns file discovery, profiles, and resource limits.

The [example](example/workflow.py) loads [profile.toml](example/profile.toml).
From the example directory, run `gwflow run --dry-run --details` with your
configured backend. After `gwflow run` and `gwflow wait`, the sample result
in `results/summary/count.txt` should be `2`. For local execution, start
`gwflow -b local workers -n 2 --max-memory 4g` in the same directory first,
and pass `-b local` before each subcommand.

## Test a checkout

Use x86-64 Linux, Python 3.12, and Conda.

```bash
conda env create -f environment.yml
conda activate gwflow-line-count-dev
scratch=$(mktemp -d)
bash scripts/build-package.sh "$scratch/package"
bash scripts/validate-package.sh "$scratch"/package/*.conda \
  "$scratch/test" 1.2.1
```

For fast checks in the development environment, run
`PYTHONPATH=src python -m unittest discover -s tests/unit -v`.
CI also checks a fresh Conda installation, cleanup, reuse, and recomputation
when a parameter changes. See [the release guide](docs/releasing.md).
