# Create a gwflow package

Use this repository as a generator. A request such as “Create a public
MOMA-AUH/gwflow-example repository from MOMA-AUH/gwflow-package-template”
covers the starter, repository policy, and verification. Releases, credentials,
and changes to existing repositories require separate instructions.

## Before creation

- Use the user's authenticated GitHub CLI. Check the active account with
  `gh auth status` and confirm it can create and administer MOMA-AUH
  repositories. Never print tokens, copy credentials, or install an App.
- Resolve the repository name and visibility from the request. Ask if either
  is unclear. Use `--no-image` when the package has no image of its own.
  The default starter publishes a public GHCR image. Both variants target
  public source and public MOMA-AUH Conda packages. For private source, review the
  publication policy with the user before enabling any public release.
- Start from a clean checkout of the template's default branch. Record the
  commit with `git rev-parse HEAD`. Read README.md and the policy files.
  Work in a new sibling directory. Never use the template's own Git history
  or push the generator, tests for the generator, or policy files as the package.
- Set `name` to the requested short name, for example `gwflow-example`.
  Reserve `gwflow-package-template`. Stop on a
  local or remote collision. Never adopt or overwrite an existing repository.

## Bootstrap

Run these commands from the template root for a **public** package.
Check each result before continuing. Use Python 3.11 or newer.
For a package without its own image, add `--no-image` to the `new.py` command.

```bash
python3 new.py "$name" --parent ..
git -C "../$name" init -b master
git -C "../$name" add --all
git -C "../$name" diff --cached --check
git -C "../$name" diff --cached --stat
```

Inspect staged files, generated names, and workflows. For image builds,
check the empty source image manifest. For `--no-image`, verify the package
omits the manifest, image build, and GHCR access.
Exclude secrets and local outputs. Preserve the sample until the user specifies
the package behavior. Verify the generated package has a `gwflow-ci` job.

```bash
git -C "../$name" commit -m "Initialize $name from gwflow-package-template $(git rev-parse --short=12 HEAD)"
gh repo create "MOMA-AUH/$name" --public --source="../$name" --remote=origin --push
gh api "repos/MOMA-AUH/$name" --jq '{id,full_name,visibility,default_branch}'
python3 github.py "$name"
```

Record the new repository ID. Verify its name, visibility, default branch
(`master`), and initial commit before applying policy. The audit returns 0 for
compliance, 1 for proposed changes, or 2 for a conflict or failure. Review
the changes, apply a clean plan with `python3 github.py "$name" --apply`, and
rerun `python3 github.py "$name"`. Require exit 0. Stop on conflicts or missing
permissions. Report partial creation and the ID so recovery can use that same
repository. Never force-push, disable a guard, or delete a repository to retry.

## Verify and hand off

- Confirm the policy audit passes, including the `gwflow` repository topic.
  Watch the push run for the initial commit and check that `gwflow-ci` actually
  passed. Report the repository URL, template commit, policy result, and CI link.
- Use PRs for all subsequent work. Keep squash-only merges, automatic branch
  deletion, linear protected history, required CI, immutable version tags,
  read-only default Actions permissions, and tag-restricted releases.
- Follow the generated README and docs/releasing.md for customization and
  release checks. For image builds, require public GHCR visibility and a verified anonymous
  digest pull before publishing to Anaconda. Keep actions pinned to full commit
  SHAs. Do not tag, publish, or set release secrets during bootstrap.

## Release guidance

Keep the [versioning guidance](template/docs/releasing.md#choose-the-version-component)
in sync across both generated variants. Preserve the consecutive-version
guard and the advisory `--change` option in generated packages.
