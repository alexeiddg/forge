"""Set up Forge in a project. Never runs application code or installs dependencies."""

import argparse
import json
import os
from pathlib import Path

SOURCE = Path(__file__).resolve().parent
SKILLS = {
    "forge": (
        "PSTACK-LICENSE.txt",
        "references/discovery.md",
        "references/planning.md",
        "references/prototype.md",
        "references/assignment.md",
        "references/implement.md",
        "references/risks.md",
        "references/refactor.md",
        "references/review.md",
    ),
    "forge-principles": ("references/choices.md", "references/architect.md"),
    "forge-goals": (),
    "forge-research": (
        "references/impact.md",
        "references/investigate.md",
        "references/runtime.md",
    ),
    "forge-verify": ("references/evidence.md", "references/driver.md"),
    "forge-understand": ("references/map.md",),
}
PRINCIPLES = ("domain", "boundaries", "retries", "enforcement")
START = "<!-- forge:v1 -->"
END = "<!-- /forge -->"
POINTER = f"""{START}
Use relevant Forge skills for project work. For plans or workflow defaults see .forge/project.json.
SDD and formal verification are separate opt-ins. See .forge/modes.md for changes.
Keep reviews read-only.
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


def seed(root, hosts, plan=None):
    root = root.resolve(strict=True)
    require(
        root.is_dir() and root != SOURCE and SOURCE not in root.parents,
        "Target the application, outside this kit.",
    )
    # A checkout of the kit inside the application is fine. Do not inspect its files.
    require(not (root / ".forge").is_symlink(), "Refusing a redirected project store.")
    store = root / ".forge"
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
            raise ValueError(
                f"Local edits or different version at {path}. Compare before updating."
            )
        pending[path] = text.encode()

    safe(config)
    require(not store.exists() or store.is_dir(), "Project store must be a directory.")
    require(
        not store.exists() or config.exists() or not any(store.iterdir()),
        "Existing .forge has no project.json. Resolve the name conflict first.",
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
        "version": 1,
        "plan": plan or (plans[0] if len(plans) == 1 else None),
        "sdd": False,
        "formal": False,
    }
    if config.exists():
        data = json.loads(config.read_text(encoding="utf-8"))
        require(
            isinstance(data, dict)
            and data.get("version") == 1
            and "plan" in data
            and (data["plan"] is None or isinstance(data["plan"], str))
            and all(type(data.get(k)) is bool for k in ("sdd", "formal")),
            "Unrecognized project config. Preserve it and review.",
        )
        require(
            not plan or data["plan"] == plan,
            "Use the installed forge.py plan command to link a different plan.",
        )
    stage(config, json.dumps(data, indent=2) + "\n", preserve=True)
    for file in (
        "forge.py",
        "pilot.py",
        "evidence.py",
        "system_map.py",
        "map.html",
        "orchestration.py",
        "budget.py",
        "coordination.py",
    ):
        stage(store / file, (SOURCE / file).read_text(encoding="utf8"))
    stage(store / ".gitignore", "/local/\n")
    stage(
        store / "verify.md",
        "# Project verification\n\nStatus: DRAFT — no result yet.\n\n"
        "Candidate local evidence: "
        + (", ".join(seen) or "inspect the target component")
        + ".\n\n## Quality requirements\n\n"
        "## Feature map\n\n"
        "- User wording and distinguishing input or entry point — pending\n"
        "- Existing check, working directory and prerequisites — pending\n"
        "- Expected effect and source of that expectation — pending\n"
        "- Observed result, revision, evidence, cleanup and limits — untested\n\n"
        "Follow the bootstrap guide for one journey. Link an existing runbook if available.\n",
        preserve=True,
    )
    for name, src in (
        ("modes.md", "modes.md"),
        ("orchestration.md", "docs/orchestration.md"),
        ("bootstrap.md", "BOOTSTRAP.md"),
        ("sdd.md", "optional/sdd-change/SKILL.md"),
        ("formal.md", "optional/formal/SKILL.md"),
    ):
        stage(store / name, (SOURCE / src).read_text(encoding="utf-8"))
    for topic in PRINCIPLES:
        rel = Path("principles") / f"{topic}.md"
        stage(store / rel, (SOURCE / rel).read_text(encoding="utf-8"))
    for host in sorted(hosts, key=lambda h: h != "codex"):
        for name, extras in SKILLS.items():
            for filename in ("SKILL.md", *extras):
                rel = Path("skills") / name / filename
                stage(root / HOSTS[host] / rel, (SOURCE / rel).read_text(encoding="utf-8"))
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
    p.add_argument("--apply", action="store_true", help="Write after reviewing the preview")
    args = p.parse_args()
    try:
        hosts = list(HOSTS) if args.host == "both" else [args.host]
        root = args.project.resolve(strict=True)
        pending, seen, plans = seed(root, hosts, args.plan)
        print(
            "Project:",
            root,
            "\nEvidence candidates:",
            seen,
            "\nPlan candidates:",
            plans,
        )
        print(
            "Agent preflight: inspect this session's allowed messaging tools and report "
            "direct, lead relay or inbox only. Delivery is untested until a peer receives a notice. "
            "See BOOTSTRAP.md. Do not start agents during setup."
        )
        for path in pending:
            print(
                "Append pointer:" if path.exists() else "Create:",
                path.relative_to(root),
            )
        if not args.apply:
            print("Preview only. Review existing instructions and host policy before --apply.")
            return
        for path, content in pending.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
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
            "Setup complete. Use forge to plan new work or .forge/bootstrap.md to verify existing behavior."
        )
    except (OSError, ValueError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
