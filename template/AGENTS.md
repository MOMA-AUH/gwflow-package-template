# Documentation style

Use US English in documentation. Use the Oxford comma in lists of three or more items.

# Package conventions

Use a feature branch and a squash PR. Keep the required job name `gwflow-ci`.
<!-- BEGIN IMAGE -->
Keep the source image manifest empty.
<!-- END IMAGE -->
Keep analysis parameters, resource limits, and file inputs separate. Update the example, recipe import test,
and integration assertions together when the public API changes.
See README.md for validation and docs/releasing.md for the release process.

# Release preparation

Write each release note paragraph or list item on one line. GitHub renders
single newlines as visible breaks. Keep blank lines between paragraphs
and preserve multiline examples in fenced code blocks.

Before preparing a release, [check the requested tag](docs/releasing.md#check-the-version-before-preparing-a-release)
with `python3 scripts/release.py check-version "$REQUESTED_TAG"`. Include the leading
`v` and resolve any error before making release changes.

Review the changes since the last published final and follow
[the versioning convention](docs/releasing.md#choose-the-version-component).
Pass `--change` with `new-tool`, `tool-upgrade`, `maintenance`, or `major`
to the check above. Adding a tool to a workflow or upgrading a standalone
tool's underlying application increments Y. Changes to existing usage,
including new tasks, retained outputs, and wrapper dependency pins, increment Z.
For a stable v1.0.0 or a major redesign, increment X. If the requested
component differs, warn the user before preparing the release, explain why,
and suggest the matching tag. Keep the requested version unless the user
changes it. A warning cannot override a failed version check.
