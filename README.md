# Plan handoff pilot

An uninstalled reference implementation for Claude Code and Codex. No service, hooks, network
calls, model pins or installer. The consumer owns its plan and its application tests.
The first release deliberately keeps authoring and distribution simple.

## Try a single assignment

Use a disposable project and files you are allowed to share with the selected host.
Copy only the three files inside `evals/export/` to the project root. Keep the reviewer’s
`evals/cases.md` outside that project. Use a fresh fixture per run.

| Host | Copy the whole `skills/plan-task` directory to | Start a new session and invoke |
| --- | --- | --- |
| Claude Code | `.claude/skills/plan-task` | `/plan-task Read master-plan.md and fix only the M1 regression.` |
| Codex CLI | `.agents/skills/plan-task` | `$plan-task Read master-plan.md and fix only the M1 regression.` |

Preserve existing files and follow managed policy. If either destination exists, compare before
installing. Remove only unchanged pilot files to uninstall. The skill itself requires no runtime.
The synthetic fixture uses Python 3. Run `python3 -B -m unittest -v test_exporter` from its root.
One of three tests should fail before the repair. All three should pass after. Inspect the diff
separately to catch scope creep. The application deliberately starts broken.

## Optional SDD

Only if wanted, copy `optional/sdd-change` beside `plan-task` under the chosen host's skill root.
Invoke `/sdd-change` in Claude Code or `$sdd-change` in Codex CLI with an explicit SDD request.
The strongest isolation is to leave this folder uninstalled. The per-task consent check in the
optional skill is an instruction, not an enforcement mechanism. Existing project policy still applies.

## Maintainer check

Run `python3 -B check.py` from this source directory. This offline check validates the pilot
files and the known baseline. It does not call an agent. This pilot borrows ideas from
[Lauren Tan’s pstack](https://github.com/cursor/plugins/tree/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack)
and uses original text and synthetic examples. No upstream code is bundled.
