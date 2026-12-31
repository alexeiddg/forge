# Experimental local phase orchestration

Use only for an explicitly requested parallel phase. The lead operates `python3 -B .forge/orchestration.py` from the original application checkout. Below, `phase` stands for that command. Forge assigns worktrees and gates local revisions. The host starts and stops sessions. No API keys, model calls, remote writes or new project defaults.

## Preview first

Read the linked plan, shared decisions and actual interfaces. Resolve factual questions from code. Verify prerequisites outside the phase separately. Keep coupled edits together. Prefer sequential work when one change dominates or boundaries are unsettled. Pilot a small representative slice before scaling a migration. Compare original and new behavior on the same inputs.

Translate just the requested tasks into JSON in memory. Preserve plan order as priority. Use exact plan IDs, relative literal files or directories, optional `after` IDs and optional exclusive `locks` for databases, ports or other shared resources. Add an edge for any required order. Include the lead in `cap` (2–4). A wave waits for its slowest task.

```json
{"cap":3,"tasks":{
  "T01":{"write":["src/price.py"]},
  "T02":{"write":["tests/test_price.py"],"locks":["test-db"],"cases":["price.test_rounding"]},
  "T03":{"write":["src/checkout.py"],"after":["T01","T02"]}
}}
```

Pipe the JSON to `phase preview`. Explain the waves, contention, verification gaps and decisions. Stop here for preview requests. The graph is a proposal. Forge checks references and ownership, but cannot infer missing semantic dependencies.

A preview with a `blocker` can inform planning but cannot start. Execution requires a clean, trusted Git project root, Git author identity, tracked plan, installed Forge files and reviewed `checks.json` and `gate.json` under `.forge`. Keep local state ignored. Inspect `python3 -B .forge/forge.py gate`. Preserve existing required checks. If these prerequisites or adequate isolation are missing, offer sequential work or manual handoff. Never claim independent verification without a separate reviewer.

Use `cases` for required observed test IDs beyond project defaults. These accumulate through later waves. A new test file can be hashed as an input without being executed. Check that the reporter actually discovers it. If a required case is missing, fix discovery separately before continuing. Standard output is one JSON response per command. Git and gate diagnostics go to standard error.

## Execute only within authorization

1. Pipe identical JSON to `phase start PREVIEW`. Use the hash printed by preview. Set a time and spend limit with the host. One lead owns the plan, run and shared Git operations. Keep the primary checkout unchanged until completion.
2. Dispatch each packet to one worker in its exact `path`. Claude Code and Codex can use their native delegation tools when enabled. Verify the actual working directory and write permissions first. Avoid a second automatic worktree. If unavailable, give the packet to a separate authorized session in that directory. Never switch providers implicitly. Pass the excerpt, relevant constraints, acceptance examples, deadline and scoped checks only. No recursive delegation. Include active reviewers and analysts in the cap.
3. Workers edit only owned paths. Leave changes unstaged. No Git mutations, dependency installs, shared services without ownership, plan edits or weakened checks. Report evidence, gaps and changed paths. Stop all workers and inspect their changes, including untracked files. Then `phase collect WAVE --stopped` creates one local candidate in a fresh review worktree. No application check runs at collection.
4. Review the combined diff before executing code. Use `phase verify CANDIDATE --execute` to run the project's registered gate there. A failure blocks the entire wave. Run additional required checks on that revision. A green gate covers only registered and explicitly required cases.
5. Give a fresh read-only reviewer the base, candidate, diff, relevant contracts and acceptance criteria. Withhold implementer reasoning. Ask for a concrete counterexample per task, shared failure modes, missing evidence and any placeholders. Verify a meaningful negative control when appropriate. On the final wave also compare the original SHA (the `origin` field) to the entire candidate. Stop the reviewer before continuing. Only after independent approval pipe findings such as `{"T01":"Boundary example checked","T02":"Test failed on old rounding"}` to `phase accept CANDIDATE --reviewer SESSION`. This attests to review. Forge checks IDs and revision, the host owns reviewer identity and the truth of findings.
6. Acceptance automatically provisions the next wave or returns `complete` and the final local SHA. Repeat from step 2. Report the candidate, observed outcomes, cost, time and remaining risks. The lead records progress once in the authorized destination. Integrating into a user's branch, publishing, tracker updates and deployment need their own authorization. Recheck changes to tested inputs.

## Recovery and limits

Use `phase status` from the lead checkout. Reconcile active sessions and files before resuming. On rejection, timeout or interruption stop all sessions first. `phase retry WAVE --stopped` provisions fresh directories from the last accepted base once. Preserve useful edits for inspection. Changed contracts, stale bases, exhausted budgets or a second failure require escalation. `phase abort RUN --stopped` releases the run without deleting work. An interrupted setup may require aborting and previewing again.

Worktrees share Git metadata and machine resources. Use a trusted repository and host sandbox. Ownership checks restrict collected non-ignored edits, not filesystem access. Review ignored files, hooks, test drivers, secrets and generated outputs separately. Local state lives in `.forge/local/wave.json` and worktrees under `.forge/local/runs/`. Only one active run per shared Git directory. Separate clones require external coordination. Before cleanup preserve the final commit on an authorized branch and reconcile uncommitted worker edits. Inspect `git worktree list` and remove only confirmed disposable worktrees. Never force cleanup automatically.
