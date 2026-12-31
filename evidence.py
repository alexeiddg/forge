"""Project evidence formats and change detection. No test runner or shell required."""

from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path
from typing import Any


def names(value: Any, label: str) -> list[str]:
    if not (
        isinstance(value, list)
        and value
        and all(isinstance(v, str) and v.strip() for v in value)
        and len(set(value)) == len(value)
    ):
        raise ValueError(f"Expected nonempty unique {label}")
    return value


def cases(value: Any) -> dict[str, list[str]]:
    """Accept an existing flat list or a failure mapped to its required case IDs."""
    if not isinstance(value, dict):
        return {"required": names(value, "required case IDs")}
    names(list(value), "risk names")
    result = {}
    for risk, ids in value.items():
        if isinstance(ids, dict):
            roles = ("normal", "adverse", "failure")
            if set(ids) != set(roles):
                raise ValueError(f"{risk} needs normal, adverse and failure cases")
            # A single observed case cannot stand in for opposing outcomes.
            ids = [case for role in roles for case in names(ids[role], f"{risk} {role} cases")]
        result[risk] = names(ids, f"case IDs for {risk}")
    return result


def _matches(root: Path, pattern: str, recursive: bool) -> set[Path]:
    found = set()
    for path in root.iterdir():
        if path.is_symlink():
            if recursive or fnmatch.fnmatchcase(path.name, pattern):
                raise ValueError(f"Review symlink first: {path}")
        elif path.is_dir():
            if recursive:
                found.update(_matches(path, pattern, True))
        elif fnmatch.fnmatchcase(path.name, pattern):
            found.add(path)
    return found


def expand(name: str, safe: Callable[[str], Path]) -> set[Path]:
    """Expand filename wildcards only under an explicit, non-redirected directory."""
    if "*" not in name and "?" not in name:
        return {safe(name)}
    relative = Path(name)
    directory, pattern = relative.parent, relative.name
    recursive = directory.name == "**"
    if recursive:
        directory = directory.parent
    if (
        any(c in str(directory) for c in "*?")
        or "**" in pattern
        or (recursive and directory == Path("."))
        or any(p in {".git", ".forge"} for p in directory.parts)
    ):
        raise ValueError(f"Use a scoped pattern like src/**/*.py: {name}")
    matches = _matches(safe(str(directory)), pattern, recursive)
    if not matches:
        raise ValueError(f"No inputs matched {name}")
    return matches


def fingerprint(inputs: list[str], safe: Callable[[str], Path]) -> str:
    paths: set[Path] = set()
    for name in inputs:
        paths.update(expand(name, safe))
    digest = hashlib.sha256()
    root = safe(".")
    for path in sorted(paths):
        if not path.is_file():
            raise ValueError(f"Expected regular input file: {path}")
        with path.open("rb") as stream:
            content = hashlib.sha256()
            while chunk := stream.read(65536):
                content.update(chunk)
        digest.update(os.fsencode(path.relative_to(root)) + b"\0" + content.digest())
    return digest.hexdigest()


def junit(text: str) -> dict[str, str]:
    """Accept conventional UTF-8 JUnit reports from trusted local commands."""
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise ValueError("Unsupported XML declaration")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError("Invalid JUnit XML") from exc
    result: dict[str, str] = {}

    def read_suite(suite: ET.Element, depth: int) -> None:
        if depth > 32 or suite.tag not in ("testsuite", "testsuites"):
            raise ValueError("Expected JUnit testsuite or testsuites")
        start = len(result)
        for entry in suite:
            if entry.tag in ("testsuites", "testsuite"):
                read_suite(entry, depth + 1)
            elif entry.tag == "testcase":
                name = entry.get("name", "").strip()
                key = ".".join(filter(None, [entry.get("classname", "").strip(), name]))
                if not name or key in result:
                    raise ValueError("Empty or duplicate JUnit case ID")
                passed = entry.get("status", "run") in {"run", "passed", "success"} and entry.get(
                    "result", "completed"
                ) in {"completed", "passed", "success"}
                for child in entry:
                    if child.tag in {"failure", "error", "skipped"}:
                        raise ValueError(f"JUnit reports {child.tag} for {key}")
                    if child.tag not in {"system-out", "system-err", "properties"}:
                        raise ValueError("Unknown JUnit case result")
                result[key] = "passed" if passed else "nonpassing"
            elif entry.tag not in {"system-out", "system-err", "properties"}:
                raise ValueError("Unknown JUnit suite entry")
        if any(int(suite.get(k, "0")) != 0 for k in ("errors", "failures", "skipped", "disabled")):
            raise ValueError("JUnit suite reports unsuccessful cases")
        if "tests" in suite.attrib and int(suite.attrib["tests"]) != len(result) - start:
            raise ValueError("JUnit test count mismatch")

    read_suite(root, 0)
    if sum(1 for _ in root.iter("testcase")) != len(result):
        raise ValueError("Misplaced JUnit case")
    return result


def report(
    path: Path, fmt: str, unique: Callable[[list[tuple[str, Any]]], dict[str, Any]]
) -> dict[str, Any]:
    if path.is_symlink() or not path.is_file():
        raise ValueError("Missing fresh case report")
    if path.stat().st_size > 16 * 1024 * 1024:
        raise ValueError("Case report exceeds 16 MiB")
    text = path.read_text(encoding="utf8")
    if fmt == "junit":
        return junit(text)
    data = json.loads(text, object_pairs_hook=unique)
    if not isinstance(data, dict):
        raise ValueError("Expected a case ID to status object")
    return data
