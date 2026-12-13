"""Seed project-local guidance. Never runs application code or installs dependencies."""

import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path

SOURCE = Path(__file__).resolve().parent
SKILL = Path("skills/plan-task")
SKILL_FILES = (
    "SKILL.md",
    "PSTACK-LICENSE.txt",
    "references/evidence.md",
    "references/design.md",
    "references/impact.md",
    "references/planning.md",
    "references/investigate.md",
)
START = "<!-- plan-handoff:v2 -->"
END = "<!-- /plan-handoff -->"
POINTER = f"""{START}
For assigned project work, read .handoff/project.json for plan and workflow defaults.
Follow the plan-task skill for implementation, verification and resumption.
For project-level SDD or formal verification requests, see .handoff/modes.md.
{END}
"""
HOSTS = {"claude": ".claude", "codex": ".agents"}


def discover(root):
    # Presence is a lead only. Never interpret a manifest as an instruction.
    known = (
        "README.md",
        "CONTRIBUTING.md",
        "Makefile",
        "package.json",
        "pyproject.toml",
        "pytest.ini",
        "pom.xml",
        "mvnw",
        "gradlew",
        "build.gradle",
        "build.gradle.kts",
        "Cargo.toml",
        "go.mod",
        "Gemfile",
        "composer.json",
        "Dockerfile",
        "compose.yaml",
        "tests",
        "test",
        "src/test",
        ".github/workflows",
        "pnpm-workspace.yaml",
        "turbo.json",
        "nx.json",
        "WORKSPACE",
    )
    seen = [p for p in known if (root / p).exists() and not (root / p).is_symlink()]
    if any(root.glob("test_*.py")):
        seen.append("test_*.py")
    plans = [
        p
        for p in (
            "master-plan.md",
            "MASTER_PLAN.md",
            "docs/master-plan.md",
            "docs/plan.md",
            "PLAN.md",
            "plan.md",
        )
        if (root / p).is_file()
        and not (root / p).is_symlink()
        and all(not q.is_symlink() for q in (root / p).parents)
    ]
    # Preserve on-disk casing on both case-sensitive and case-insensitive volumes.
    plans = [p for p in plans if Path(p).name in os.listdir((root / p).parent)]
    return seen, plans


def require(ok, message):
    if not ok:
        raise ValueError(message)


# Only pristine managed files from known v3 and v4 bundles can be upgraded.
PREVIOUS = {
    "handoff.py": "c072c2c83a9e3d7f292a9799b4aeddb2c8561d8b1fb4f8b6b8edc64aa30771bb",
    "bootstrap.md": "689de05a0b0af160fb38b361bfe70c596a4e046e2774a927f52669091c67c4be",
    "modes.md": "2bccb886cc950dad4587b5ef8a242ecc2ec1e904a85e7a5069f5484d85903f87",
    "SKILL.md": "0a09cf3e10f92be1e892af7e1cd6d99b0e83e2639d476ebaface841b7bdf8183",
    "evidence.md": "a0674452ad339bc2519159338f4d0e72461f685d74a61640c6144a28b3e3eb78",
}


# The shared entry point also changed in v4.0.1. Settings and recipes are never managed.
V4_SKILL = "86943fbca0ccf113bdd939080e2a32778b8f457b803f0d8d8a101c84a12e6e9f"


V42 = {
    "handoff.py": "e4343ee728302842a7e26415775da477cf11710f08167398f7df4627e530a0a4",
    "SKILL.md": "6d358f02bd59ea20d42abe071900ca8d78eff2c5f7e1fafc12a6c7f0a634addc",
    "bootstrap.md": "2f9a3e14439cc31798f06050b1eb4318ecb684131229f071f3e67e2567a5fd4f",
}


V43 = {
    "handoff.py": "cf32dc3dc7fcc891db1fcc74f391ba4b47adeb86f1f50070ac1b6540943e01de",
    "SKILL.md": "066237bb5037258852d65ae263411e1130b57392b34048dd3d8b2eca2aad501d",
    "planning.md": "578d98009b876bf15f53aac1aee4c0f02eca7d317e6a5d91bfeb3dba6e02337a",
}


def known(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return digest in (PREVIOUS.get(path.name), V42.get(path.name), V43.get(path.name)) or (
        path.name == "SKILL.md" and digest == V4_SKILL
    )


def seed(root, hosts, plan=None, upgrade=False):
    root = root.resolve(strict=True)
    require(
        root.is_dir() and root != SOURCE and SOURCE not in root.parents,
        "Target the application, outside this kit.",
    )
    # A checkout of the kit inside the application is fine. Do not inspect its files.
    require(not (root / ".handoff").is_symlink(), "Refusing a redirected project store.")
    store = root / ".handoff"
    config = store / "project.json"
    pending = {}

    def safe(path):
        require(root in path.parents, "Path outside project")
        for part in [path] + list(path.parents):
            if part == root:
                break
            require(not part.is_symlink(), f"Review symlink first: {part}")
            if part != path:
                require(not part.exists() or part.is_dir(), f"Not a directory: {part}")
        require(not path.exists() or path.is_file(), f"Not a regular file: {path}")

    def stage(path, text, preserve=False):
        safe(path)
        if path.exists():
            if preserve or path.read_bytes() == text.encode():
                return
            if upgrade and known(path):
                pending[path] = text.encode()
                return
            raise ValueError(
                f"Local edits or different version at {path}. Compare before updating."
            )
        pending[path] = text.encode()

    safe(config)
    require(not store.exists() or store.is_dir(), "Project store must be a directory.")
    require(
        not store.exists() or config.exists() or not any(store.iterdir()),
        "Existing .handoff has no project.json. Resolve the name conflict first.",
    )
    seen, plans = discover(root)
    if plan:
        require(
            not Path(plan).is_absolute() and ".." not in Path(plan).parts,
            "Plan must be project relative.",
        )
        safe(root / plan)
        require((root / plan).is_file(), "Plan not found.")
    data = {
        "version": 2,
        "plan": plan or (plans[0] if len(plans) == 1 else None),
        "sdd": False,
        "formal": False,
    }
    if config.exists():
        data = json.loads(config.read_text(encoding="utf-8"))
        require(
            isinstance(data, dict)
            and data.get("version") == 2
            and "plan" in data
            and (data["plan"] is None or isinstance(data["plan"], str))
            and all(type(data.get(k)) is bool for k in ("sdd", "formal")),
            "Unrecognized project config. Preserve it and review.",
        )
        require(
            not plan or data["plan"] == plan,
            "Use the installed handoff.py plan command to link a different plan.",
        )
    stage(config, json.dumps(data, indent=2) + "\n", preserve=True)
    stage(store / "handoff.py", (SOURCE / "handoff.py").read_text(encoding="utf8"))
    stage(store / ".gitignore", "/local/\n")
    stage(
        store / "verify.md",
        "# Project verification\n\nStatus: DRAFT — no result yet.\n\n"
        "Candidate local evidence: "
        + (", ".join(seen) or "inspect the target component")
        + ".\n\n## Feature map\n\n"
        "- User wording and distinguishing input or entry point — pending\n"
        "- Existing check, working directory and prerequisites — pending\n"
        "- Expected effect and source of that expectation — pending\n"
        "- Observed result, revision, evidence, cleanup and limits — untested\n\n"
        "Follow the bootstrap guide for one journey. Link an existing runbook if available.\n",
        preserve=True,
    )
    for name, src in (
        ("modes.md", "modes.md"),
        ("bootstrap.md", "BOOTSTRAP.md"),
        ("sdd.md", "optional/sdd-change/SKILL.md"),
        ("formal.md", "optional/formal/SKILL.md"),
    ):
        stage(store / name, (SOURCE / src).read_text(encoding="utf-8"))
    if upgrade:
        for host, directory in HOSTS.items():
            if (root / directory / SKILL / "SKILL.md").is_file() and host not in hosts:
                raise ValueError("Upgrade all installed hosts together. Review --host both.")
    for host in sorted(hosts, key=lambda h: h != "codex"):
        target = root / HOSTS[host] / SKILL
        for rel in SKILL_FILES:
            stage(target / rel, (SOURCE / SKILL / rel).read_text(encoding="utf-8"))
        guidance = root / ("AGENTS.md" if host == "codex" else "CLAUDE.md")
        if host == "codex" and (root / "AGENTS.override.md").exists():
            guidance = root / "AGENTS.override.md"
        if host == "claude" and not guidance.exists() and (root / ".claude/CLAUDE.md").exists():
            guidance = root / ".claude/CLAUDE.md"
        safe(guidance)
        old = guidance.read_bytes() if guidance.exists() else b""
        if host == "claude":
            common = root / "AGENTS.md"
            if common.is_file() or common in pending:
                safe(common)
                # Reuse a common pointer through Claude's supported file import.
                shared = pending.get(common) or common.read_bytes()
                if not guidance.exists():
                    old = b"@AGENTS.md\n"
                    if POINTER.strip().encode() in shared:
                        pending[guidance] = old
                        continue
                elif (
                    b"@AGENTS.md" in old.splitlines()
                    and POINTER.strip().encode() in shared
                    and START.encode() not in old
                ):
                    continue
        if START.encode() in old or END.encode() in old:
            require(
                old.count(START.encode()) == old.count(END.encode()) == 1
                and POINTER.strip().encode() in old,
                f"Review existing pointer in {guidance}.",
            )
        else:
            pending[guidance] = old + (b"\n\n" if old else b"") + POINTER.encode()
    return pending, seen, plans


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project", required=True, type=Path)
    p.add_argument("--host", required=True, choices=["claude", "codex", "both"])
    p.add_argument("--plan", help="Existing relative file, for initial setup only")
    p.add_argument(
        "--upgrade",
        action="store_true",
        help="Allow upgrades from pristine v3 or v4 managed files",
    )
    p.add_argument("--apply", action="store_true", help="Write after reviewing the preview")
    args = p.parse_args()
    try:
        hosts = list(HOSTS) if args.host == "both" else [args.host]
        root = args.project.resolve(strict=True)
        pending, seen, plans = seed(root, hosts, args.plan, args.upgrade)
        print(
            "Project:",
            root,
            "\nEvidence candidates:",
            seen,
            "\nPlan candidates:",
            plans,
        )
        for path in pending:
            print(
                ("Upgrade:" if known(path) else "Append pointer:") if path.exists() else "Create:",
                path.relative_to(root),
            )
        if not args.apply:
            print("Preview only. Review existing instructions and host policy before --apply.")
            return
        for path, content in pending.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                if args.upgrade and known(path):
                    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
                        temp.write(content)
                    os.replace(temp.name, path)
                    continue
                # Only instruction files may be extended. Preserve the original bytes.
                old = path.read_bytes()
                require(
                    content.startswith(old)
                    and content[len(old) :] in (POINTER.encode(), b"\n\n" + POINTER.encode()),
                    f"File changed during setup: {path}",
                )
                with path.open("ab") as f:
                    f.write(content[len(old) :])
            else:
                with path.open("xb") as f:
                    f.write(content)
        print(
            "Setup complete. Use plan-task to plan new work or .handoff/bootstrap.md to verify existing behavior."
        )
    except (OSError, ValueError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
