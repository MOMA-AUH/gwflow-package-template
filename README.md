# gwflow package template

Start a public MOMA-AUH Task package from a working example. Use the same
GitHub settings and required check across packages. The starting point is
[gwflow-dna-read-alignment at cda3594](https://github.com/MOMA-AUH/gwflow-dna-read-alignment/tree/cda35942ca1646ecb8cbe34caf21fb856d82d986)
and its MIT-licensed CI and release scripts.

## Create a local package

Clone this repository and run the generator with Python 3.11 or newer.
Use your own package name in place of `gwflow-read-qc`.

```bash
gh repo clone MOMA-AUH/gwflow-package-template
cd gwflow-package-template
python3 new.py gwflow-read-qc --parent ..
```

This creates `../gwflow-read-qc/` and refuses to overwrite an existing
directory. The distribution, Conda package, GitHub repository, and GHCR image
share the same name. The Python import becomes `gwflow_read_qc`.
The command makes no network requests and creates no Git history.

[template/](template/) is itself a runnable package. Its text example has
one retained output and a parameter that affects reuse. Run it before
changing the Task. See the [package README](template/README.md) for commands.

| Keep consistent | Customize in the first PR |
| --- | --- |
| `src/<module>/` and explicit public exports | Replace the example inputs, parameters, resources, Task, and exports. Update the recipe import test. |
| `example/` and installed-package tests | Replace the example files and expected results. Exercise cleanup, reuse, and changed parameters. |
| `images/runtime/` | Choose tools, regenerate the explicit Linux lock, and add image probes. Keep the base pinned by digest. |
| `pyproject.toml`, noarch recipe, and release guide | Write the description, supported versions, README, and release notes. Check the license. |
| `gwflow-ci` and protected tags | Keep the job name stable even when internal jobs change. Retain the source manifest as `{}`. |

This first version assumes one public Apptainer image, Linux x86-64, Python
3.12, gwflow 1.1.0 through the latest stable 1.x, and the MOMA-AUH Conda
channel. Multi-image or private deployments need a separate release design.

## Bootstrap GitHub

When ready to publish the starter, inspect the files and use an authenticated
GitHub CLI with repository administration access. The following example
**creates a public repository**. Run it from this template directory.
For a private project, review the public image and release assumptions first.

```bash
name=gwflow-read-qc
git -C "../$name" init -b master
git -C "../$name" add .
git -C "../$name" commit -m "Start $name from the gwflow package template"
gh repo create "MOMA-AUH/$name" --public --source="../$name" --remote=origin --push
python3 github.py "$name"
```

The initial push seeds the default branch. The last command prints the
proposed changes without writing. Exit code 0 means the baseline matches,
1 means changes are available, and 2 means a conflict or API error.
Review the plan, then apply it before inviting contributors.

```bash
python3 github.py "$name" --apply
python3 github.py "$name"
```

The script checks for the expected job key in the default branch's
`ci.yml`. Confirm that GitHub actually reports a green `gwflow-ci` on
the first push and the first PR. After seeding, make all changes through PRs.
The script reads back the policy after applying. Writes are separate API
calls. If interrupted, inspect the audit again before retrying.

## What the baseline covers

| Scope | Policy |
| --- | --- |
| [Repository](policy/repository.json) | Squash only, auto-merge off, and delete merged head branches. |
| [Default branch](policy/branch.json) | PR required, linear history, up-to-date GitHub Actions `gwflow-ci`, no force pushes, deletion, or bypass actors. |
| [Tags](policy/tag.json) | Block updates and deletion of `v*` tags. Tag creation is a separate permission. |
| [Actions](policy/workflow.json) | Read-only token by default. Workflows cannot approve PRs. Pin external actions by commit and let Dependabot propose updates. |
| [Release environment](policy/environment.json) | Restrict `anaconda-release` to [version tags](policy/deployment.json). Store the upload token as an environment secret. |

**Review policy.** The alignment repo requires a PR with zero mandatory
approvals. This allows a solo maintainer to merge after CI. Keep that
default while working solo. For two or more active reviewers, set
`required_approving_review_count` to 1 and enable
`dismiss_stale_reviews_on_push` and `required_review_thread_resolution`
in the branch policy. The audit accepts stronger review requirements.

**Before releasing**, decide who can create version tags. Restrict creation
with a separate tag ruleset for release maintainers, or require an independent
reviewer on the deployment environment. Tag immutability alone does not
authorize the creator. Configure the environment secret, grant GHCR access,
and verify public image visibility as described in the
[release guide](template/docs/releasing.md). The bootstrap leaves secrets,
team memberships, package visibility, and reviewer assignments alone.
Never tag the unmodified sample as a production release.

## Keep existing packages aligned

Run `python3 github.py gwflow-dna-read-alignment` for a read-only comparison.
The audit checks repository-owned policy and the CI job key. It does not
evaluate inherited organization rules or prove that a workflow ran.
It adds missing rulesets on apply, preserves unrelated rules, and stops on
same-name conflicts or conflicting environment restrictions. Review existing
rules before applying, since extra required checks continue to apply.

For the alignment repo, keep `mapping-ci` while adding `gwflow-ci` with
the same prerequisites. Update the release guard and docs in that PR.
When both checks pass, require the new check, retire the old requirement,
then remove the old job in a second PR. Review the current write-default
Actions token and PR approval permission as part of the migration.

For a growing group of packages, use an
[organization ruleset](https://docs.github.com/en/organizations/managing-organization-settings/creating-rulesets-for-repositories-in-your-organization)
if the GitHub plan supports it. Target an explicit package list or custom
property so the engine, template, and experimental repos stay independent.
Move branch and tag enforcement there once every selected package emits the
shared check. Adjust the audit to recognize inherited policy before removing
repository rules. Continue checking merge settings per repository.

[GitHub templates](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-repository-from-a-template)
copy files. This generator also renames packages. Neither propagates future
edits to existing repositories. Version this starter and roll out changes
via PRs. Once a second real package confirms the common steps, extract those
steps into versioned reusable workflows and pin callers by commit. Keep
the fixtures, image definitions, and public API in each package.

## Test this starter

```bash
python3 -m unittest discover -s tests -v
```

The generator and policy tests run offline. The [Linux workflow](.github/workflows/ci.yml)
renders a second package name, builds the SIF and Conda artifact, and runs
the installed tests. It has no publication jobs.
