# gwflow package template

Start a public MOMA-AUH Task package from a working example. Use the same
GitHub settings and required check across packages.

## Create with an AI assistant

Ask an assistant with access to your authenticated GitHub CLI to
“Create a public MOMA-AUH/gwflow-example repository from
MOMA-AUH/gwflow-package-template. Follow its [AGENTS.md](AGENTS.md),
apply the repository policy, and verify CI.” Replace the example name
with your package name. For a package without its own image, ask for
`--no-image`. The policy automatically adds the `gwflow` GitHub
topic so you can find packages by searching for `org:MOMA-AUH topic:gwflow`.
Release credentials are configured separately.

## Create a local package

Clone this repository and run the generator with Python 3.11 or newer.
Use your own package name in place of `gwflow-example`.

```bash
gh repo clone MOMA-AUH/gwflow-package-template
cd gwflow-package-template
python3 new.py gwflow-example --parent ..
```

This creates `../gwflow-example/` and refuses to overwrite an existing
directory. The distribution, Conda package, GitHub repository, and default GHCR image
share the same name. The Python import becomes `gwflow_example`.
The command makes no network requests and creates no Git history.

### Packages without their own image

For a shared library, a composite Task that delegates execution to other
packages, or a Task that runs directly on the worker, use the following command.

```bash
python3 new.py gwflow-example --no-image --parent ..
```

The example runs with Python on the worker. CI still builds the Conda package,
tests fresh installs, and exercises cleanup and reuse. The [release workflow](no-image/docs/releasing.md)
qualifies and publishes the Conda package and GitHub release notes. It needs
no Apptainer, image manifest, or GHCR permissions. The same GitHub policy
and required `gwflow-ci` check apply to both variants.

### Customize the starter

[template/](template/) is itself a runnable package. Its text example has
one retained output and a parameter that affects reuse. Run it before
changing the Task. See the [package README](template/README.md) for commands.

| Keep consistent | Customize in the first PR |
| --- | --- |
| `src/<module>/` and explicit public exports | Replace the example inputs, parameters, resources, Task, and exports. Update the recipe import test. |
| `example/` and installed-package tests | Replace the example files and expected results. Exercise cleanup, reuse, and changed parameters. |
| `images/runtime/envs/` (default only) | [Choose tools and lock each environment](template/README.md#change-the-runtime). Add image probes. Keep the base pinned by digest. |
| `pyproject.toml`, noarch recipe, and release guide | Write the description, supported versions, README, and release notes. Check the license. |
| `gwflow-ci` and protected tags | Keep the job name stable even when internal jobs change. For image builds, retain the source manifest as `{}`. |

The default image includes one Conda environment named `runtime`. Additional
environments share the same public Apptainer image and release. Each target
selects its environment with `micromamba run -p /opt/conda/envs/<name>`.

The template assumes Linux x86-64, Python
3.12, gwflow 1.2.1 through the latest stable 1.x, and the MOMA-AUH Conda
channel. Multi-image or private deployments need a separate release design.

## Bootstrap GitHub

When ready to publish the starter, inspect the files and use an authenticated
GitHub CLI with repository administration access. The following example
**creates a public repository**. Run it from this template directory.
For a private project, review the public image and release assumptions first.

```bash
name=gwflow-example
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
| [Topics](policy/topics.json) | Add `gwflow` and preserve existing repository topics. |
| [Default branch](policy/branch.json) | PR required, linear history, up-to-date GitHub Actions `gwflow-ci`, no force pushes, deletion, or bypass actors. |
| [Tags](policy/tag.json) | Block updates and deletion of `v*` tags. Tag creation is a separate permission. |
| [Actions](policy/workflow.json) | Read-only token by default. Workflows cannot approve PRs. Pin external actions by commit and let Dependabot propose updates. |
| [Release environment](policy/environment.json) | Restrict `anaconda-release` to [version tags](policy/deployment.json). Store the upload token as an environment secret. |

**Review policy.** The default policy requires a PR and zero approvals.
A solo maintainer can merge once CI passes. To require an independent review, set
`required_approving_review_count` to 1 and enable
`dismiss_stale_reviews_on_push` and `required_review_thread_resolution`
in the branch policy. The audit accepts stronger review requirements.

**Before releasing**, decide who can create version tags. Restrict creation
with a separate tag ruleset for release maintainers, or require an independent
reviewer on the deployment environment. Tag immutability alone does not
authorize the creator. Configure the environment secret for either variant.
For image builds, grant GHCR access
and verify public image visibility as described in the
[release guide](template/docs/releasing.md). The bootstrap leaves secrets,
team memberships, package visibility, and reviewer assignments alone.
Never tag the unmodified sample as a production release.

## Apply the policy to existing packages

For a read-only audit, replace `gwflow-example` with your repository name.

```bash
python3 github.py gwflow-example
```

The audit checks repository-owned policy and the CI job key. It does not
evaluate inherited organization rules or prove that a workflow ran.
It adds missing rulesets on apply, preserves unrelated rules, and stops on
same-name conflicts or conflicting environment restrictions. Review existing
rules before applying, since extra required checks continue to apply.

If the repository already requires a different CI check, keep it running
while you add `gwflow-ci` with the same prerequisites. Update the release
guard and documentation in that PR. Once both checks pass, require
`gwflow-ci` before retiring the old requirement. Remove the old job in a
follow-up PR. Review the default Actions token permissions and whether
workflows can approve PRs.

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
via PRs. When several packages share the same steps, extract them into
versioned reusable workflows and pin callers by commit. Keep
the fixtures, image definitions, and public API in each package.

## Maintain and test the generator

Keep shared files in `template/` so both variants use the same release checks.
Enclose image-specific sections in `# BEGIN IMAGE` and `# END IMAGE` comments
(HTML comments in Markdown). Use `# NO IMAGE ` before a host-only line.
The generator removes the markers. Keep the default sample runnable directly
from the checkout. For substantially different files, put a replacement at
the same relative path under `no-image/`. List image-only files or top-level
directories in `IMAGE_ONLY` in `new.py`.

```bash
python3 -m unittest discover -s tests -v
```

The offline tests render a new package and exercise its GHCR lookup, digest
pull, first build, and failure handling with simulated registry and Apptainer
responses. The [Linux workflow](.github/workflows/ci.yml) adds a second locked
environment to a smoke package, runs the generated CI image command, checks
both OpenSSL versions, builds the Conda artifact, and runs the installed tests.

A separate job builds and tests a generated `--no-image` package on a fresh
runner. Both jobs must pass for `gwflow-ci` to succeed.

Packages with images [reuse public SIFs by fingerprint](template/docs/releasing.md#qualify-the-source).
A confirmed missing image triggers a local build, including before the first
release. Both paths run full qualification. Only a package release can publish
an image. The template workflow has no publication jobs.

## Formatting release notes

GitHub displays single newlines in release prose as line breaks. Write each
paragraph or list item on one line and separate paragraphs with a blank line.
Both starters test the assembled notes, including the installation instructions.
The test uses `markdown-it-py` from the gwflow test environment to distinguish
wrapped prose from Markdown structure and code.

## Choosing a release number

Both generated variants include [versioning guidance](template/docs/releasing.md#choose-the-version-component).
Add `--change` to the version check to get advice on which component to
increment. For example, a new analysis tool in a workflow increments Y,
while exposing additional output from an existing tool increments Z.
The mandatory consecutive-release check still applies.
