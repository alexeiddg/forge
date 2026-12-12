"""Build a deterministic source ZIP and manifest from a reviewed Git revision."""

import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def archive():
    head = git("rev-parse", "HEAD").decode().strip()
    names = (ROOT / "release-files.txt").read_text().splitlines()
    files = {}
    for row in git("ls-tree", "-rz", head).split(b"\0"):
        if not row:
            continue
        meta, raw = row.split(b"\t", 1)
        name = raw.decode()
        mode, kind, oid = meta.decode().split()
        if mode != "100644" or kind != "blob":
            raise SystemExit(f"Unexpected file type: {name}")
        files[name] = git("cat-file", "blob", oid)
    if sorted(files) != names:
        raise SystemExit("Review tracked paths against release-files.txt")
    manifest = dict(
        revision=head, sha256={k: hashlib.sha256(v).hexdigest() for k, v in files.items()}
    )
    files["MANIFEST.json"] = (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode()
    result = io.BytesIO()
    with ZipFile(result, "w") as out:
        for name, data in sorted(files.items()):
            entry = ZipInfo("plan-handoff/" + name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            out.writestr(entry, data)
    return result.getvalue()


if __name__ == "__main__":
    if git("status", "--porcelain").strip():
        raise SystemExit("Commit or isolate pending changes before building")
    data = archive()
    if data != archive():
        raise SystemExit("Non-repeatable archive")
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist/plan-handoff.zip"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
    print(hashlib.sha256(data).hexdigest(), output)
