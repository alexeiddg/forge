"""Offline release checks, using supported CPython."""

import ast
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from bootstrap import PRINCIPLES, SKILLS

ROOT = Path(__file__).resolve().parent
FIXTURE = ROOT / "evals/export"


def require(condition, detail):
    if not condition:
        raise SystemExit(detail)


def check_skill(folder):
    skill = ROOT / folder
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    header = re.match(r"---\nname: ([a-z0-9-]+)\ndescription: ([^\n]+)\n---\n", text)
    require(header and header[1] == skill.name and header[2].strip(), f"Bad header in {skill}")
    for doc in skill.rglob("*.md"):
        check_links(skill, doc)
    print(f"Validated {folder}")
    return len(header[2].split()), len(text.split())


def check_links(skill, doc):
    text = doc.read_text(encoding="utf-8")
    for ref in re.findall(r"\]\(([^)]+)\)", text):
        path = (doc.parent / ref).resolve()
        require(skill in path.parents and path.is_file(), f"Bad reference {ref}")
    for topic in re.findall(r"\.forge/principles/([a-z-]+)\.md", text):
        require(topic in PRINCIPLES, f"Unknown principle {topic}")


def check_fixture():
    original = (FIXTURE / "exporter.py").read_text(encoding="utf-8")
    tests = (FIXTURE / "test_exporter.py").read_text(encoding="utf-8")
    tree = ast.parse(original)
    func = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "export_csv"
    )
    require(
        ast.unparse(func.body[0]) == "if not records:\n    return ''",
        "Review the CSV regression fixture",
    )
    del func.body[0]
    repaired = ast.unparse(tree)
    # Resolve only fixture test IDs. Never execute commands embedded in project notes.
    example = (ROOT / "evals/verify.md").read_text(encoding="utf-8")
    targets = re.findall(r"`(test_exporter\.ExportTests\.test_\w+)`", example)
    require(len(targets) == len(set(targets)) == 3, "Expected three distinct example targets")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "test_exporter.py").write_text(tests, encoding="utf-8")
        (folder / "master-plan.md").write_bytes((FIXTURE / "master-plan.md").read_bytes())
        for label, source in (("baseline", original), ("control repair", repaired)):
            (folder / "exporter.py").write_text(source, encoding="utf-8")
            run = subprocess.run(
                [sys.executable, "-B", "-m", "unittest", "-v", "test_exporter"],
                cwd=folder,
                capture_output=True,
                text=True,
                timeout=15,
            )
            report = run.stdout + run.stderr
            require("Ran 3 tests" in report, report)
            if label == "baseline":
                require(
                    run.returncode == 1
                    and "FAIL: test_empty_export_preserves_header" in report
                    and "FAILED (failures=1)" in report,
                    report,
                )
            else:
                require(run.returncode == 0 and report.strip().endswith("OK"), report)
            for target in targets:
                probe = subprocess.run(
                    [sys.executable, "-B", "-m", "unittest", "-v", target],
                    cwd=folder,
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                output = probe.stdout + probe.stderr
                broken = label == "baseline" and target.endswith(
                    ".test_empty_export_preserves_header"
                )
                expected = "FAILED (failures=1)" if broken else "OK"
                require(
                    probe.returncode == int(broken)
                    and "Ran 1 test" in output
                    and output.strip().endswith(expected),
                    f"{target}\n{output}",
                )
            grade = subprocess.run(
                [sys.executable, "-B", str(ROOT / "evals/grade.py"), str(folder), "--execute"],
                capture_output=True,
                text=True,
                timeout=40,
            )
            require(
                grade.returncode == (1 if label == "baseline" else 0), grade.stdout + grade.stderr
            )
            print(f"Verified {label} and {len(targets)} individual routes")


def check_replay():
    rows = "pair,kind,baseline,reviewed\na,defect,clear,finding\na,healthy,blocked,finding\n"
    for sample in (
        rows,
        rows.split("a,healthy")[0],
        rows + "a,healthy,clear,clear\n",
        rows.replace("clear", "unknown"),
    ):
        result = subprocess.run(
            [sys.executable, "-B", str(ROOT / "evals/replay.py")],
            input=sample,
            text=True,
            capture_output=True,
            timeout=10,
        )
        if sample != rows:
            require(result.returncode and "Invalid evaluation" in result.stderr, result.stderr)
            continue
        require(result.returncode == 0, result.stderr)
        summary = json.loads(result.stdout)
        require(
            summary["pairs"]
            == summary["baseline"]["missed"]
            == summary["baseline"]["blocked_controls"]
            == summary["reviewed"]["caught"]
            == summary["reviewed"]["false_alarms"]
            == 1,
            result.stdout,
        )
    print("Verified paired review scoring and rejected missing, duplicate and invalid rows")


if __name__ == "__main__":
    require(
        {p.name for p in (ROOT / "skills").iterdir()} == set(SKILLS),
        "Default skills changed. Keep optional workflows separate.",
    )
    sizes = [check_skill(f"skills/{name}") for name in SKILLS]
    discovery = sum(pair[0] for pair in sizes)
    print("Discovery description words:", discovery)
    require(len(sizes) <= 6 and discovery <= 80, "Review discovery cost before adding guidance")
    print("Longest entry in words:", max(pair[1] for pair in sizes))
    for name, extras in SKILLS.items():
        folder = ROOT / "skills" / name
        files = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
        require(files == {"SKILL.md", *extras}, f"Installer mismatch in {name}")
    for topic in PRINCIPLES:
        require((ROOT / f"principles/{topic}.md").is_file(), f"Missing {topic}")
    check_skill("optional/sdd-change")
    check_skill("optional/formal")
    check_fixture()
    check_replay()
