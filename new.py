"""Render the runnable sample as a new MOMA-AUH package directory."""

import argparse
import re
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent / "template"
NO_IMAGE = TEMPLATE.with_name("no-image")
IMAGE_ONLY = {
    "images", "scripts/runtime_image.py", "tests/unit/test_runtime_image.py",
    "src/gwflow_line_count/image-manifest.json",
}
SAMPLE = "gwflow-line-count"
IGNORE = {
    ".git", ".DS_Store", ".venv", "__pycache__", "build", "dist", ".pytest_cache",
    ".gwf", ".gwflow", "results", "work", ".env",
}


def package_name(value):
    if len(value) > 100 or not re.fullmatch(r"gwflow-[a-z][a-z0-9]*(?:-[a-z0-9]+)*", value):
        raise argparse.ArgumentTypeError("Use gwflow- followed by lowercase hyphenated words")
    return value


def select_variant(text, no_image):
    """Keep the checkout runnable with an image and strip directives from both outputs."""
    output = []
    image_block = False
    for line in text.splitlines(keepends=True):
        comment = line.strip()
        if comment in ("# BEGIN IMAGE", "<!-- BEGIN IMAGE -->"):
            if image_block:
                raise ValueError("Nested image block")
            image_block = True
        elif comment in ("# END IMAGE", "<!-- END IMAGE -->"):
            if not image_block:
                raise ValueError("Unexpected end of image block")
            image_block = False
        elif comment.startswith("# NO IMAGE "):
            if image_block:
                raise ValueError("Host alternative inside image block")
            if no_image:
                output.append(line.replace("# NO IMAGE ", "", 1))
        elif not (no_image and image_block):
            output.append(line)
    if image_block:
        raise ValueError("Unclosed image block")
    return "".join(output)


def render(name, parent, *, no_image=False):
    dest = parent.resolve() / package_name(name)
    if dest.is_relative_to(TEMPLATE) or dest.is_relative_to(NO_IMAGE):
        raise ValueError("Choose a destination outside the template")
    module = name.replace("-", "_")

    def rename(text):
        return text.replace(SAMPLE, name).replace(SAMPLE.replace("-", "_"), module)

    # Read everything before creating the destination. Never merge into an existing tree.
    files = {}
    roots = (TEMPLATE, NO_IMAGE) if no_image else (TEMPLATE,)
    for root in roots:
        if not root.is_dir() or root.is_symlink():
            raise ValueError(f"Expected a template directory at {root}")
        for path in sorted(root.rglob("*")):
            relative = path.relative_to(root)
            if any(part in IGNORE or part.endswith(".egg-info") for part in relative.parts):
                continue
            if path.is_symlink():
                raise ValueError(f"Unexpected symlink in template {relative}")
            if no_image and (relative.parts[0] in IMAGE_ONLY or relative.as_posix() in IMAGE_ONLY):
                continue
            if path.is_file() and path.suffix not in {".pyc", ".pyo"}:
                if root == NO_IMAGE and rename(str(relative)) not in files:
                    raise ValueError(f"No matching template file for override {relative}")
                content = select_variant(path.read_text(encoding="utf-8"), no_image)
                files[rename(str(relative))] = rename(content)
    dest.mkdir()
    for relative, content in files.items():
        path = dest / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", type=package_name)
    parser.add_argument("--no-image", action="store_true",
                        help="Run the example on the host and publish only the Conda package")
    parser.add_argument("--parent", type=Path, default=Path.cwd(), help="Existing output directory")
    args = parser.parse_args()
    try:
        print(render(args.name, args.parent, no_image=args.no_image))
    except (OSError, ValueError) as error:
        parser.error(str(error))
