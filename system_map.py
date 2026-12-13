"""Local architecture snapshots. Only declared evidence is read, never executed."""

import hashlib
import json
import subprocess
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

Json = dict[str, Any]
Resolve = Callable[[str], Path]
MARK = '<script type="application/json" id="snapshot">'


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def inventory(root: Path) -> Json:
    """Index names, not contents. Bound console output even for a monorepo."""
    try:
        raw = subprocess.check_output(
            [
                "git",
                "--no-optional-locks",
                "-c",
                "core.fsmonitor=false",
                "ls-files",
                "-z",
                "--cached",
                "--others",
                "--exclude-standard",
                "--",
                ".",
            ],
            cwd=root,
            timeout=30,
            stderr=subprocess.DEVNULL,
        )
    except (subprocess.SubprocessError, OSError) as exc:
        raise ValueError("Git inventory unavailable. Inspect authorized roots directly.") from exc
    areas: Counter[str] = Counter()
    suffixes: Counter[str] = Counter()
    manifests = []
    for entry in sorted(set(raw.split(b"\0")) - {b""}):
        p = Path(entry.decode("utf8", errors="replace"))
        if set(p.parts) & {
            ".forge",
            ".agents",
            ".claude",
            "node_modules",
            "vendor",
            ".venv",
            "__pycache__",
        }:
            continue
        areas[p.parts[0] if len(p.parts) > 1 else "."] += 1
        suffixes[p.suffix.lower() or "(none)"] += 1
        if p.name in {
            "package.json",
            "Cargo.toml",
            "pom.xml",
            "pyproject.toml",
            "go.mod",
            "build.gradle",
            "build.gradle.kts",
            "Dockerfile",
            "compose.yaml",
            "main.tf",
            "Makefile",
            "CMakeLists.txt",
            "requirements.txt",
        } or p.suffix in {".csproj", ".sln"}:
            manifests.append(p.as_posix())
    return dict(
        paths=sum(areas.values()),
        areas=areas.most_common(40),
        extensions=suffixes.most_common(20),
        manifests=manifests[:40],
        omitted_areas=max(0, len(areas) - 40),
        omitted_manifests=max(0, len(manifests) - 40),
    )


def fields(item: Any, *keys: str) -> None:
    if not isinstance(item, dict) or not all(
        isinstance(item.get(k), str) and item[k].strip() for k in keys
    ):
        raise ValueError("Expected text fields: " + ", ".join(keys))


def rows(item: Json, name: str) -> list[Any]:
    value = item.get(name)
    if not isinstance(value, list) or not value:
        raise ValueError(f"Expected a nonempty {name} list")
    return value


def resolve_map(spec: Json, safe: Resolve, checks: Json) -> Json:
    """Build a projection. Never include source text, arbitrary fields or command lines."""
    fields(spec, "title", "purpose", "scope")
    files: dict[str, list[str]] = {}
    fingerprints: dict[str, str] = {}
    nodes: dict[str, Json] = {}

    def evidence(item: Json) -> Json:
        state = item["state"]
        if state not in ("code", "planned", "open"):
            raise ValueError("Expected code, planned or open")
        refs = item.get("refs", [])
        if not isinstance(refs, list) or (state != "open" and not refs):
            raise ValueError("Code and planned claims need references")
        lines = []
        for pair in refs:
            if (
                not isinstance(pair, list)
                or len(pair) != 2
                or not all(isinstance(v, str) and v.strip() for v in pair)
            ):
                raise ValueError("Each reference needs [relative path, unique line fragment]")
            name, anchor = pair
            path = safe(name)
            if not path.is_file() or any(
                part.lower() in {".git", ".forge"} for part in Path(name).parts
            ):
                raise ValueError(
                    f"Expected a project source outside Git and Forge metadata: {name}"
                )
            if name not in files:
                content = path.read_bytes()
                fingerprints[name] = digest(content)
                files[name] = content.decode("utf8").splitlines()
            matches = [n for n, line in enumerate(files[name], 1) if anchor in line]
            if len(matches) != 1:
                raise ValueError(f"{name}: expected one matching line, found {len(matches)}")
            lines.append(f"{name}:{matches[0]}")
        if state == "code" and all(
            Path(ref[0]).suffix.lower() in {".md", ".rst", ".txt", ".adoc"} for ref in refs
        ):
            raise ValueError("Code claims need an implementation reference beyond prose")
        result: Json = dict(state=state, refs=lines)
        if "check" in item:
            fields(item, "check")
            key = item["check"]
            if key not in checks:
                raise ValueError(f"Unknown check {key}")
            result["check"] = key
            fingerprints["check:" + key] = digest(json.dumps(checks[key], sort_keys=True).encode())
        return result

    for node in rows(spec, "components"):
        fields(node, "id", "name", "role", "state")
        if node["id"] in nodes:
            raise ValueError("Duplicate component ID")
        nodes[node["id"]] = dict(
            id=node["id"], name=node["name"], role=node["role"], **evidence(node)
        )
    flows = []
    for flow in rows(spec, "flows"):
        fields(flow, "name")
        steps = []
        for step in rows(flow, "steps"):
            fields(step, "from", "to", "title", "detail", "data", "state")
            ends = [step["from"], step["to"]]
            if not all(k in nodes for k in ends) or ends[0] == ends[1]:
                raise ValueError("Use two different, declared endpoints")
            if step["state"] == "code" and any(nodes[k]["state"] != "code" for k in ends):
                raise ValueError("A code step must connect implemented components")
            steps.append(
                {
                    **{k: step[k] for k in ("from", "to", "title", "detail", "data")},
                    **evidence(step),
                }
            )
        flows.append(dict(name=flow["name"], steps=steps))
    return dict(
        title=spec["title"],
        purpose=spec["purpose"],
        scope=spec["scope"],
        components=list(nodes.values()),
        flows=flows,
        fingerprints=fingerprints,
        spec=digest(json.dumps(spec, sort_keys=True).encode()),
    )


def render(template: str, data: Json) -> str:
    if template.count(MARK) != 1:
        raise ValueError("Invalid map template")
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    return template.replace(MARK, MARK + payload)


def compare(template: str, snapshot: str, data: Json) -> list[str]:
    _, marker, tail = snapshot.partition(MARK)
    if not marker:
        raise ValueError("Invalid map snapshot")
    saved = json.loads(tail.partition("</script>")[0])
    if not isinstance(saved, dict) or not isinstance(saved.get("fingerprints"), dict):
        raise ValueError("Missing map fingerprints")
    old = saved["fingerprints"]
    new = data["fingerprints"]
    changes = sorted(k for k in set(old) | set(new) if old.get(k) != new.get(k))
    if saved.get("spec") != data["spec"]:
        changes.append("map definition")
    data["revision"] = saved.get("revision")
    if not changes and render(template, data) != snapshot:
        changes.append("template or rendered output")
    return changes
