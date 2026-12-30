# Qualify and publish a workflow release

The version in `pyproject.toml` sets the package version and its matching release tag. The release workflow starts when GitHub receives that protected tag.

## Prepare access

Enable Actions for the repository. Keep the default workflow token read-only. Protect the default branch and require the GitHub Actions check named `gwflow-ci`. Apply the update and deletion rules to `v*` tags. Grant tag creation only to authorized maintainers through the organization's release process.

Configure the GitHub environment `anaconda-release` to allow deployments only from tags matching `v*`. Store `ANACONDA_API_TOKEN` as a GitHub Actions environment secret. Give the token upload access for the workflow package in the MOMA-AUH Anaconda.org channel. The Conda upload job uses the environment and reads the environment secret. The release notes job requests `contents: write`.

## Choose the version component

Use the change since the last published final release to choose which
component of `vX.Y.Z` to increment. If several descriptions apply, use
the highest applicable component.

| Change | Increment | `--change` |
| --- | --- | --- |
| First stable release or major redesign | X | `major` |
| Add a distinct analysis tool to a composite workflow | Y | `new-tool` |
| Upgrade the analysis application wrapped by a standalone package | Y | `tool-upgrade` |
| Change an existing tool's use, parameters, tasks, retained outputs, dependency pins, or bug fixes | Z | `maintenance` |

For example, adding LINX to a workflow advances `v0.6.1` to `v0.7.0`.
Adding a germline task for the same LINX application advances `v0.7.0`
to `v0.7.1`. Upgrading the underlying LINX application increments Y
in the standalone wrapper. Updating the workflow's wrapper pin increments Z.

Include the change type in the preflight to get a warning and a suggested
tag when the proposed component differs. The check relies on your
classification. A warning leaves the requested tag unchanged. The existing
consecutive-version guard still rejects invalid jumps. For a first release
there is no previous component to compare.

```bash
python3 scripts/release.py check-version "$REQUESTED_TAG" --change maintenance
```

## Check the version before preparing a release

From the package repository, run the read-only check with the proposed tag.
Replace the example with your requested version.

```bash
REQUESTED_TAG=v0.1.3
python3 scripts/release.py check-version "$REQUESTED_TAG"
```

The check uses this package's latest published final GitHub release. From
`v0.1.2`, the allowed next versions are `v0.1.3`, `v0.2.0`, and `v1.0.0`.
Increment one component by one and reset all lower components to zero.
Use three decimal components without leading zeros. Put the `v` only in
the tag. For a new repository, the first release can use any valid base
version, such as `v0.1.0`, once GitHub confirms there is no published final.

For an explicit prerelease, use the same allowed base with an `aN`, `bN`,
or `rcN` suffix, an optional `.devN`, or just `.devN`. Examples include
`v0.1.3rc1` and `v0.2.0a1.dev2`. GitHub marks these as prereleases, so they
do not advance the final release baseline.

Pull request CI checks changes to the package version before building the
package. The release workflow checks again when the protected tag is pushed.
A failed lookup stops the check. Resolve the error before tagging.

## Qualify the source

1. Set the intended version in `pyproject.toml`. Check the Conda build number and string in `conda-recipe/meta.yaml`.
   Write the opening of the GitHub release notes in `docs/releases/v<version>.md` as part of the same PR. Lead with what workflow users can do or what changes for them. Include any upgrade steps, access requirements, or compatibility changes they need to act on. The publisher adds the tested install command, the workflow example, and a collapsed section with checksums and test evidence. See [the v0.1.0 summary](releases/v0.1.0.md) for an example.
   Keep each paragraph or list item on one source line. GitHub Releases displays
   single newlines as line breaks. Separate paragraphs with blank lines and
   preserve line breaks in fenced code blocks.
2. Merge the reviewed change through the protected default branch.
3. Wait for the default-branch push run of `ci.yml` to complete successfully.
4. When authorized to publish, tag that commit with `v` followed by the exact package version.

CI builds the noarch package and runs installed unit and integration tests in a fresh Conda environment for gwflow 1.2.1 and the latest stable 1.x. The starter runs directly on the worker with Python.

After a merge, the push run can reuse a successful pull request run. It compares Git tree hashes, which identify the files and paths in each checkout. If the hashes match and the test evidence is available, the push run links to the pull request run in its summary. Otherwise, it runs the full qualification. The release guard still requires a successful `gwflow-ci` check on the default-branch push run for the tagged commit.

## Follow the publication

The workflow serializes releases and allows the active release to finish. GitHub queues up to 100 pending releases in this group. [GitHub concurrency documentation](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)

The package build copies the working sources and disables Conda's automatic upload. The workflow saves the Conda file, `release.json`, and `SHA256SUMS` before testing. The qualification job installs the saved artifact and runs both test suites.

The upload job compares any existing Anaconda.org distribution with the saved checksum and file contents. A fresh channel environment then installs the exact version and build using a new package cache. The channel test checks the downloaded bytes, installed Conda record, and full fixture. Each test job saves the environment lock, unit log, and fixture evidence with its run attempt. The release notes contain the tested installation command.

## Resume a run

Open the existing tagged run. Inspect the failed job and its logs. Correct the transient credential, channel-indexing, or runner issue. Rerun the failed jobs in the same run. Request a rerun only when authorized to execute the workflow.

Once a final release is published, a new authorization for that same version fails the version check. Before publication, a complete rerun checks for the original `release-package` artifact by run ID. It verifies saved checksums and source identities. The workflow reuses any matching Conda distribution or release. A conflict stops publication. Investigate it before deciding on a new release identity. Keep saved artifacts available through the retry period.

## Use a released build

Use the exact channel, version, build, and gwflow version in the GitHub release notes.
