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

Before preparing a release, [check the requested tag](docs/releasing.md#check-the-version-before-preparing-a-release)
with `python3 scripts/release.py check-version "$REQUESTED_TAG"`. Include the leading
`v` and resolve any error before making release changes.
