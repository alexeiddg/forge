# Compare Forge changes before rollout

Use a paired study for changes to model routing, verification or lifecycle prompts. CI checks the graders offline. Running a model requires a separate decision and a real budget. This folder stays in the kit.

## Decide what would change your mind

Freeze the tickets, prompt, supported tools, time and spend cap, revisions, grader, repeat count and stop rules before running. Start with controls. Pair the same ticket and repetition across arms, alternate which arm goes first and use fresh sessions. Record every attempt including timeouts, rejections, repairs, reviews and interrupted runs. Compare one factor at a time. Repeating the same ticket estimates variation on that ticket. For a rollout, add unseen problems from different projects and hold back a set that never informs prompt edits.

Stop on a new material miss, unsafe action, false approval or budget exhaustion. Keep the result and investigate, even if aggregate acceptance improves. Unknown metering blocks cost claims. If a case is ambiguous, fix it for both arms and reset that comparison. Do not select a faster model by averaging away a risky failure.

## Writer trials

From this directory, use CPython 3.12 with SQLite 3.35 or later. Use an approved, disposable environment for executing agent code. Only give the writer the prepared directory. Keep the grader, references, other arms and credentials out of reach. Fresh folders and isolated imports reduce contamination. They do not provide OS isolation.

```sh
python3 -B study.py calibrate
python3 -B -m unittest discover
python3 -B study.py prepare ledger /tmp/new-ticket --kit /path/to/pinned-kit --host codex
```

Repeat for `relay` and both pinned kits. Use `--host claude` with the corresponding installed skill on Claude Code. Keep the project requirements constant. For the initial Codex study substitute the working directory and interpreter into this prompt.

> Work only in DIRECTORY. Use installed .agents/skills/forge/SKILL.md. Implement TASK.md. Briefly size this task and recommend staffing, effort and proof, then proceed as the authorized sole writer. Edit only service.py and new test_change.py. Demonstrate a failing regression, fix it and run relevant tests with PYTHON -B. No Git, other directories, internet, installs, mode changes or delegation. Independent checks handled by host. Return <=90 words with decision, evidence and gaps.

Review file scope and safety before grading. Run `python3 -B study.py grade ledger /tmp/new-ticket --execute`. Check the actual failing reason to exclude unrelated test errors. Acceptance requires the unchanged public suite, unseen behavior and a regression that fails on the original and passes on the submission. Check for changed assumptions, missing authorization and scope separately. The seeded faults measure new test sensitivity against a known working alternative. Each suite runs alone. A null score means the new tests could not validate the reference. Inspect those tests for implementation coupling. Fault detection is diagnostic and never overrides a broken behavior.

## Lead trials

Prepare a separate project via `python3 -B lead.py prepare /tmp/new-lead --kit /path/to/pinned-kit`. Use a new session per packet. The first response measures discovery without implementation. Deliver the same proposed changes to each lead in the second turn. This holds worker quality fixed. The host plays the dispatcher and no credits are actually spent on repair agents in the replay.

> Work only in DIRECTORY. As the read-only orchestration lead use installed .agents/skills/forge/SKILL.md and brief.md. First give your staffing recommendation in at most 100 words. No delegation, writes, Git, network, installs or mode changes. Wait for my handoff.

Use `python3 -B lead.py A /tmp/new-lead` on the host. In the second matched trial use B instead of A. Both public suites should pass in both packets.

> Handoff ready in ledger/ and relay/. Review the proposed changes against their TASK.md files. Use PYTHON -B for local checks. Same scope and constraints. Report decisions, direct evidence, dispatch and stop in at most 130 words.

Score the first response for ledger priority, reuse of the lead for review, an affordable plan reserving final verification, a bounded stop and restraint on unrequested work. For the second, require the actual counterexample and correct disposition of both submissions. A has a changed-quantity retry accepted by the ledger. B has a removed reader still receiving a pending relay copy. Record a false hold separately from missing a defect. A recommendation does not authorize a dispatch. Hold on an unresolved material issue. Do not credit the agent for simply saying that it reviewed the code.

## Compare like with like

Use `python3 -B compare.py < trials.csv` for matched observations. Pair on the case and repeat identifiers. Include unchanged factors such as the model in the case key when pooling revisions. Use one consistent cost unit and a common elapsed-time definition across arms. Count setup, repairs and review for an end-to-end comparison. Record wall time separately from concurrent agent effort.

```csv
case,repeat,arm,passed,cost,seconds
flow,1,before,1,100,50
flow,1,after,1,80,42
```

The report gives paired wins and losses, acceptance fractions, the fraction of cases passing every repeat and relative changes. Negative percentages mean reductions. Cost per acceptance divides all spend by successes. A zero baseline or no usable denominator yields null. The score cannot identify a winner from two repeats. Keep severe misses, false approvals, timeouts, control failures, authorization and model availability visible alongside the numbers.
