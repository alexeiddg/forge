# Plan handoff · project pilot v3

One task, an observable result and a reusable project record. The starter works from a folder. It has no hooks, remote service, account requirement or model dependency. Use the authorized host for each repository.

## For the agent reading this folder

When asked to bootstrap project verification, follow [BOOTSTRAP.md](BOOTSTRAP.md). Target the application named by the operator, never the kit or its sample. Use the current host unless both are explicitly requested. The installer runs locally with Python 3.9 or later and only seeds files. You still need to investigate the project and prove the recipe. Never treat the install message as evidence that the application works.

## For the project owner

Clone the bundle beside your application or into an unused folder such as `.tools/plan-handoff` inside it. Keep that nested checkout out of the parent commit and test discovery. Prefer a sibling for projects that recursively scan tests. The installer leaves the kit independent of the application. You can remove the source checkout after setup. Keep the original bundle for future projects.

Open the application in your chosen host and say:

> Read ../plan-handoff/README.md and bootstrap verification for this project. Use the existing master plan. Map a user phrase to one representative journey and rerun its check from a clean state. Keep SDD and formal verification off.

The source path can be any location you explicitly authorize, including a folder inside the project. A nested clone alone never activates the system. The setup is repository-scoped and adds a small pointer to existing host guidance. No global configuration changes.

After bootstrap, try these requests in fresh sessions:

- “Continue M1.” If several tasks could match, identify the one you mean.
- “Use SDD for this task only.” The next assignment returns to the project default.
- “Enable SDD for this project.” The agent changes one setting in `.handoff/project.json`.
- “We will use formal verification for this project. Start with duplicate delivery after retry.” This requests a property and evidence, without authorizing new dependencies or claiming a proof.
- “Disable both options for this project.” Existing tests, specs and proofs remain intact.
- “Refresh verification after the build change.” Read `.handoff/bootstrap.md` and recheck only affected recipes.

For a manual preview, run `python3 /path/to/plan-handoff/bootstrap.py --project . --host claude` from the application root. Choose `codex` or `both` where appropriate. Add `--plan docs/master-plan.md` when needed. Add `--apply` to write. Follow the bootstrap guide afterward. Review the diff. Do not commit private state or incidental generated files. Use a fresh session after setup if the host cached instructions or skills. Explicit fallback commands are `/plan-task` for Claude Code and `$plan-task` in Codex CLI.

## From a report to a check

A report like “blank spreadsheet” could mean missing headings or missing data. In `.handoff/verify.md`, connect the user's wording and the distinguishing input to the existing project command and expected result. A ready example lives in [the CSV fixture guide](evals/verify.md). Keep the map with the project and the latest unfinished task in the separate local checkpoint. No new service or scheduled job.

**Existing v2 projects** can use this checkout’s [refresh guide](BOOTSTRAP.md) directly to update one recipe without reinstalling. For a lasting upgrade, review and merge the guide into `.handoff/bootstrap.md` and `skills/plan-task/SKILL.md` into each installed host's corresponding copy. Preserve local edits. The pointer and settings still use schema v2. The installer will refuse to overwrite different files.

## Ownership and removal

- `.handoff/project.json` stores the plan pointer and two independent booleans. The application owns this file and `verify.md`. Settings are instructions, not an access control.
- `.handoff/modes.md`, `bootstrap.md`, `sdd.md` and `formal.md` are reference material outside skill discovery. Only `plan-task` is registered per selected host. No need to load all references at once.
- `.handoff/local/` is ignored by Git. A current handoff there can pass between permitted hosts in the same checkout. For other machines, share sanitized progress through the existing plan or issue with approval. Git only carries deliberately tracked and committed files. Memory here never depends on personal transcripts.
- Reapplying the same setup preserves settings, recipes and checkpoints. The script rejects conflicting managed copies. Inspect local changes before any upgrade. Use a clean working tree or record the setup diff separately. To uninstall, revert only the added pointer between the markers, any new import created by setup and the installed skill copies. Preserve application-owned notes, checkpoints and tests. Setup is additive and does not automatically roll back an interrupted filesystem write.

## Evaluation

Run `python3 -B check.py` and `python3 -B -m unittest -v test_bootstrap` from this kit. The deliberately faulty `evals/export` is a disposable training project. Keep the grader and control repair outside it. See [evaluation cases](evals/cases.md). This pilot borrows ideas from [pstack](https://github.com/cursor/plugins/tree/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack) and includes original instructions and synthetic examples.
