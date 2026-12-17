"""Offline XZ input validation. No Nikon image or connected camera is required."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
patches = root / "tools/z50fw/patches"
release = root / "builds/sd-menu-xz"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


chain = read(patches / "chain.json")
node = "XZ"
seen = set()
while node != "stock":
    if node in seen:
        raise SystemExit(f"Dependency cycle at {node}")
    seen.add(node)
    info = chain["builds"][node]
    parent = info["parent"]
    base = chain["stock"] if parent == "stock" else chain["builds"][parent]
    patch = read(patches / info["patch"])
    if (patch["format"] != "z50patch/1" or patch["name"] != node or patch["parent"] != parent
            or any(patch["base"][k] != base[k] or patch["target"][k] != info[k] for k in ("sha256", "size"))):
        raise SystemExit(f"Metadata mismatch at {node}")
    for start, value in patch["runs"]:
        if start < 0 or start + len(bytes.fromhex(value)) > info["size"]:
            raise SystemExit(f"Out-of-range patch in {node}")
    node = parent
kit = read(release / "kit.sha256.json")
if len(kit) != 98 or len(seen) != 21:
    raise SystemExit(f"Unexpected input count: {len(seen)} patches / {len(kit)} files")
for name, expected in kit.items():
    if hashlib.sha256((release / "kit" / name).read_bytes()).hexdigest() != expected:
        raise SystemExit(f"Checksum mismatch: {name}")
print(f"XZ-INPUTS-PASS {len(seen)} patch descriptors / {len(kit)} file hashes. No firmware built.")
