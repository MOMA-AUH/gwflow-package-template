"""Render the runnable sample as a new MOMA-AUH package directory."""

import argparse
import re
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent / "template"
SAMPLE = "gwflow-line-count"
IGNORE = {
    ".git", ".DS_Store", ".venv", "__pycache__", "build", "dist", ".pytest_cache",
    ".gwf", ".gwflow", "results", "work", ".env",
}


def package_name(value):
    if len(value) > 100 or not re.fullmatch(r"gwflow-[a-z][a-z0-9]*(?:-[a-z0-9]+)*", value):
        raise argparse.ArgumentTypeError("Use gwflow- followed by lowercase hyphenated words")
    return value


def render(name, parent):
    dest = parent.resolve() / package_name(name)
    if dest.is_relative_to(TEMPLATE):
        raise ValueError("Choose a destination outside the template")
    module = name.replace("-", "_")

    def rename(text):
        return text.replace(SAMPLE, name).replace(SAMPLE.replace("-", "_"), module)

    # Read everything before creating the destination. Never merge into an existing tree.
    files = {}
    for path in sorted(TEMPLATE.rglob("*")):
        relative = path.relative_to(TEMPLATE)
        if any(part in IGNORE or part.endswith(".egg-info") for part in relative.parts):
            continue
        if path.is_symlink():
            raise ValueError(f"Unexpected symlink in template {relative}")
        if path.is_file() and path.suffix not in {".pyc", ".pyo"}:
            files[rename(str(relative))] = rename(path.read_text(encoding="utf-8"))
    dest.mkdir()
    for relative, content in files.items():
        path = dest / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", type=package_name)
    parser.add_argument("--parent", type=Path, default=Path.cwd(), help="Existing output directory")
    args = parser.parse_args()
    try:
        print(render(args.name, args.parent))
    except (OSError, ValueError) as error:
        parser.error(str(error))
