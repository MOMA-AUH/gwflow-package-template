"""Cross-check Conda's installed record and import location."""

import hashlib
import json
# BEGIN IMAGE
import os
# END IMAGE
import sys
from importlib.metadata import version
from importlib.resources import files
from pathlib import Path
from urllib.parse import urlparse

artifact, gwflow_version, mode = sys.argv[1:]
artifact = Path(artifact)
package = "gwflow-line-count"
record_path, = Path(sys.prefix, "conda-meta").glob(f"{package}-*.json")
record = json.loads(record_path.read_text())
url = urlparse(record["url"])
digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
module = Path(files("gwflow_line_count")).resolve()
if not (record["name"] == package and record["subdir"] == "noarch"
        and record["fn"] == artifact.name == f"{package}-{record['version']}-{record['build']}.conda"
        and record["sha256"] == digest and version(package) == record["version"]
        and version("gwflow") == gwflow_version and sys.version_info[:2] == (3, 12)
        and module.is_relative_to(Path(sys.prefix).resolve())):
    sys.exit("Installed identities differ from the selected package or environment")
# BEGIN IMAGE
expected_manifest = {}
if os.environ.get("IMAGE_REF"):
    expected_manifest["runtime"] = {
        "registry_ref": os.environ["IMAGE_REF"], "sif_sha256": os.environ["SIF_SHA"]
    }
manifest = module / "image-manifest.json"
if json.loads(manifest.read_text()) != expected_manifest:
    sys.exit("Installed image manifest differs from the selected image")
# END IMAGE
if mode == "channel":
    if (url.netloc != "conda.anaconda.org"
            or url.path.lower() != f"/moma-auh/noarch/{artifact.name}".lower()):
        sys.exit(f"Unexpected channel origin {url.geturl()}")
elif url.scheme != "file":
    sys.exit(f"Unexpected local package origin {url.geturl()}")
print(f"{artifact.name} {digest} | gwflow {gwflow_version} | {module}")
