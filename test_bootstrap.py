"""Local file and fixture checks. No live model or remote service is needed."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bootstrap import SKILLS, SOURCE, START


class ProjectTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.cfg = self.root / ".forge/project.json"

    def run_setup(self, host="both", *extra, apply=True, fail=False, kit=SOURCE):
        args = [
            sys.executable,
            "-B",
            str(kit / "bootstrap.py"),
            "--host",
            host,
            "--project",
            str(self.root),
            *extra,
        ]
        if apply:
            args.append("--apply")
        proc = subprocess.run(args, capture_output=True, text=True, timeout=10)
        self.assertEqual(proc.returncode, 2 if fail else 0, proc.stderr)
        return proc.stdout + proc.stderr

    def files(self):
        return {
            p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()
        }

    def test_preview_is_read_only(self):
        self.assertIn("Preview only", self.run_setup(apply=False))
        self.assertFalse(self.files())

    def test_ordinary_defaults_and_both_hosts(self):
        self.run_setup()
        self.assertEqual(
            json.loads(self.cfg.read_text()), dict(version=1, plan=None, sdd=False, formal=False)
        )
        self.assertEqual((self.root / "CLAUDE.md").read_text(), "@AGENTS.md\n")
        self.assertEqual((self.root / "AGENTS.md").read_text().count(START), 1)
        for host in (".agents", ".claude"):
            skills = (self.root / host / "skills").glob("*/SKILL.md")
            self.assertEqual({s.parent.name for s in skills}, set(SKILLS))
        before = self.files()
        self.run_setup()
        self.assertEqual(before, self.files())

    def test_host_references_resolve_and_match_source(self):
        self.run_setup()
        source = SOURCE / "skills"
        for host in (".agents", ".claude"):
            target = self.root / host / "skills"
            expected = {f.relative_to(source) for f in source.rglob("*") if f.is_file()}
            self.assertEqual(
                {f.relative_to(target) for f in target.rglob("*") if f.is_file()}, expected
            )
            for rel in expected:
                self.assertEqual((target / rel).read_bytes(), (source / rel).read_bytes())
        self.assertFalse((self.root / ".forge" / "local").exists())

    def test_preserve_local_guide_when_adding_host(self):
        self.run_setup("codex")
        guide = self.root / ".agents/skills/forge-research/SKILL.md"
        guide.write_text("Team consumer constraints")
        before = self.files()
        self.run_setup("both", fail=True)
        self.assertEqual(before, self.files())

    def test_host_isolation_and_all_shared_principles(self):
        self.run_setup("codex")
        self.assertFalse((self.root / ".claude").exists())
        self.assertFalse((self.root / "evals").exists())
        for file in (SOURCE / "principles").glob("*.md"):
            target = self.cfg.parent / "principles" / file.name
            self.assertEqual(target.read_bytes(), file.read_bytes())
        self.assertTrue((self.cfg.parent / "sdd.md").is_file())
        self.assertTrue((self.cfg.parent / "formal.md").is_file())
        self.assertFalse(any(self.root.glob(".*/skills/*/references/*sdd*")))

    def test_late_conflict_is_read_only_across_hosts(self):
        skill = self.root / ".claude/skills/forge-verify/references/driver.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("Team verification")
        before = self.files()
        self.run_setup("both", fail=True)
        self.assertEqual(self.files(), before)

    def test_shared_feature_map_survives_reinstall(self):
        shutil.copytree(SOURCE / "evals/export", self.root, dirs_exist_ok=True)
        self.run_setup("claude")
        recipe = self.cfg.parent / "verify.md"
        self.assertIn("test_*.py", recipe.read_text())
        self.assertEqual(list(self.root.rglob("verify.md")), [recipe])
        recipe.write_bytes((SOURCE / "evals/verify.md").read_bytes())
        before = self.files()
        self.run_setup("claude")
        self.assertEqual(self.files(), before)
        self.run_setup("codex")
        self.assertEqual(list(self.root.rglob("verify.md")), [recipe])
        self.assertEqual(recipe.read_bytes(), before[Path(".forge/verify.md")])
        self.assertFalse(any(self.root.rglob("*.pyc")))

    def test_claude_only_existing_guidance(self):
        f = self.root / ".claude/CLAUDE.md"
        f.parent.mkdir()
        f.write_bytes(b"Existing rules\r\n")
        self.run_setup("claude")
        self.assertTrue(f.read_bytes().startswith(b"Existing rules\r\n"))
        self.assertFalse((self.root / "AGENTS.md").exists())
        self.assertFalse((self.root / ".agents").exists())

    def test_claude_preserves_existing_common_guidance(self):
        f = self.root / "AGENTS.md"
        f.write_text("Keep existing instructions")
        self.run_setup("claude")
        self.assertEqual(f.read_text(), "Keep existing instructions")
        self.assertTrue((self.root / "CLAUDE.md").read_text().startswith("@AGENTS.md\n"))

    def test_codex_override(self):
        f = self.root / "AGENTS.override.md"
        f.write_text("Keep it")
        self.run_setup("codex")
        self.assertTrue(f.read_text().startswith("Keep it"))
        self.assertIn(START, f.read_text())
        self.assertFalse((self.root / "CLAUDE.md").exists())

    def test_adding_host_preserves_settings_recipe_and_local_checkpoint(self):
        (self.root / "master-plan.md").write_text("M1")
        self.run_setup("codex")
        self.assertEqual(json.loads(self.cfg.read_text())["plan"], "master-plan.md")
        local = self.cfg.parent / "local"
        local.mkdir()
        (local / "latest.md").write_text("M1 pending")
        (self.cfg.parent / "verify.md").write_text("tested recipe")
        for sdd, formal in [(True, False), (True, True), (False, True), (False, False)]:
            profile = dict(json.loads(self.cfg.read_text()), sdd=sdd, formal=formal)
            self.cfg.write_text(json.dumps(profile))
            self.run_setup()
            self.assertEqual(json.loads(self.cfg.read_text()), profile)
            self.assertEqual((local / "latest.md").read_text(), "M1 pending")
            self.assertEqual((self.cfg.parent / "verify.md").read_text(), "tested recipe")

    @unittest.skipUnless(shutil.which("git"), "Requires local Git")
    def test_git_ignore(self):
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.run_setup()
        subprocess.run(
            ["git", "check-ignore", "-q", ".forge/local/latest.md"], cwd=self.root, check=True
        )

    def test_conflicting_skill_cancels_before_writing(self):
        f = self.root / ".claude/skills/forge/SKILL.md"
        f.parent.mkdir(parents=True)
        f.write_text("Team-owned")
        before = self.files()
        self.assertIn("Local edits", self.run_setup(fail=True))
        self.assertEqual(before, self.files())

    def test_preserve_unrelated_forge_directory(self):
        self.cfg.parent.mkdir()
        (self.cfg.parent / "settings.toml").write_text("enabled = true")
        before = self.files()
        self.assertIn("name conflict", self.run_setup(fail=True))
        self.assertEqual(self.files(), before)

    def test_redirected_store_is_rejected(self):
        try:
            (self.root / ".forge").symlink_to(self.root, target_is_directory=True)
        except OSError:
            self.skipTest("Symlinks unavailable")
        self.assertIn("redirected", self.run_setup(fail=True))

    def test_plan_choice_and_validation(self):
        (self.root / "PLAN.md").write_text("first")
        (self.root / "master-plan.md").write_text("second")
        self.assertIn("relative", self.run_setup("codex", "--plan", "../PLAN.md", fail=True))
        self.run_setup("codex", "--plan", "PLAN.md")
        self.assertEqual(json.loads(self.cfg.read_text())["plan"], "PLAN.md")
        self.cfg.write_text('{"sdd": "false"}')
        self.assertIn("Unrecognized", self.run_setup(fail=True))

    def test_plan_uses_actual_casing(self):
        (self.root / "PLAN.md").write_text("M1")
        self.run_setup()
        self.assertEqual(json.loads(self.cfg.read_text())["plan"], "PLAN.md")

    def test_ambiguous_plan_stays_unset(self):
        for name in ("master-plan.md", "PLAN.md"):
            (self.root / name).write_text(name)
        self.run_setup()
        self.assertIsNone(json.loads(self.cfg.read_text())["plan"])

    def test_nested_kit_does_not_supply_plan(self):
        kit = self.root / "vendor/kit"
        shutil.copytree(SOURCE, kit, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        self.run_setup(kit=kit)
        self.assertIsNone(json.loads(self.cfg.read_text())["plan"])
        self.assertIn("DRAFT", (self.cfg.parent / "verify.md").read_text())
