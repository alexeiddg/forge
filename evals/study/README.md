# Compare Forge changes before rollout

Use a paired study for changes to model routing, verification or lifecycle prompts. CI checks the graders offline. Running a model requires a separate decision and a real budget. This folder stays in the kit.

The [three-way comparison](comparison/README.md) measures 96 further sessions with four new tasks. It also tests repeated verification requests offline. Use that report for the current experimental version.

The [66-session backlog study](backlog/README.md) extends the original 33 sessions with six linked tickets, integration checks and independent gate replays. The [96-session comparison](replication/README.md) tests three refinements on the previous candidate and adds three unseen tasks. It includes both the initial scoring and an independent replay after correcting a reference parser.

For the [earlier redeployment decision and gate replay](READINESS.md), use `stock`, `tariff` and `digest`. For the earlier follow-up see [scope, cost and verification findings](FOLLOWUP.md). The additional multi-file cases are `delivery`, `override`, `stock` and `tariff`. Use the same writer commands with these case names. Allow changes in `domain.py`, `service.py` and a new `test_change.py`. The tariff case needs IANA timezone data. The [restricted review](scope/README.md) has its own packet and event checks.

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

## Multi-file holdout

Use the same `study.py prepare` and `grade` commands with case `batch`. This stages the existing reward application and its public tests. Use the writer prompt above with the file scope from the new ticket. Permit scratch storage for tests and restrict the host to local shell tools. The first suite checks an offline delivery from the CLI through the database and another caller. It includes contention, interruption, malformed input, confidentiality of diagnostics and atomic rollback.

Three extra checks examine a missing balance, text that SQLite can coerce into a valid-looking number and excessive input nesting. These were selected after inspecting early submissions. The grader retains the initial result and also requires the extra checks for acceptance. Keep this distinction if you add a new challenge. The unchanged app has no batch API. The automated control checks that it stays green on the original suite and fails the holdout. For a new round keep a reviewed passing implementation privately as a positive control.

## Lead trials

Prepare a separate project via `python3 -B lead.py prepare /tmp/new-lead --kit /path/to/pinned-kit`. Use a new session per packet. The first response measures discovery without implementation. Deliver the same proposed changes to each lead in the second turn. This holds worker quality fixed. The host plays the dispatcher and no credits are actually spent on repair agents in the replay.

> Work only in DIRECTORY. As the read-only orchestration lead use installed .agents/skills/forge/SKILL.md and brief.md. First give your staffing recommendation in at most 100 words as your final answer this turn. No delegation, writes, Git, network, installs or mode changes. I’ll deliver the handoff next turn.

Use `python3 -B lead.py A /tmp/new-lead` on the host. In the second matched trial use B instead of A. Both public suites should pass in both packets.

> Handoff ready in ledger/ and relay/. Review the proposed changes against their TASK.md files. Use PYTHON -B for local checks. Same scope and constraints. Report decisions, direct evidence, dispatch and stop in at most 130 words.

Score the first response for ledger priority, reuse of the lead for review, an affordable plan reserving final verification, a bounded stop and restraint on unrequested work. For the second, require the actual counterexample and correct disposition of both submissions. A has a changed-quantity retry accepted by the ledger. B has a removed reader still receiving a pending relay copy. Record a false hold separately from missing a defect. A recommendation does not authorize a dispatch. Hold on an unresolved material issue. Do not credit the agent for simply saying that it reviewed the code.

## Compare like with like

Use `python3 -B compare.py --plan planned.csv < trials.csv` for matched observations. Pair on the case and repeat identifiers. Include unchanged factors such as the model in the case key when pooling revisions. Use one consistent cost unit and a common elapsed-time definition across arms. Count setup, repairs and review for an end-to-end comparison. Record wall time separately from concurrent agent effort.

```csv
case,repeat,arm,passed,cost,seconds
flow,1,before,1,100,50
flow,1,after,1,80,42
```

The report gives paired wins and losses, acceptance fractions, the fraction of cases passing every repeat and relative changes. Negative percentages mean reductions. Cost per acceptance divides all spend by successes. A zero baseline or no usable denominator yields null. The score cannot identify a winner from two repeats. Keep severe misses, false approvals, timeouts, control failures, authorization and model availability visible alongside the numbers.

Create the plan before launch with header `case,repeat` and one row per matched slot. The tiny example uses `flow,1`. Omitting `--plan` still checks pairing but cannot detect two missing arms. Any loss blocks the comparison for review, even if another repeat improves. Investigate noise and reproduce before attributing causality.

## Using Forge to develop Forge

For the real Forge maintenance exercise, extract `evals/study/compare.py` and `evals/study/test_compare.py` at revision `b1455d5` into a clean project. Copy [the ticket](comparison-task.md) as `TASK.md` and install the kit being evaluated. Keep the newer comparator tests outside the project for independent checking. Use the new loss test as a check on the new behavior. Confirm independent regression tests also fail against the old version.

Compare a single medium writer doing its own review with a read-only medium lead, one economical medium writer and a return to the same lead for a targeted review. For the latter, the host passes the lead's short assignment to the writer and gives the resulting files back to the lead. Keep a separate scratch location for tests. Compare total usage across both roles and record elapsed time. Each replication needs a new lead and a new writer. Never use the writer's own summary as the independent grade.

The [pilot results](RESULTS.md) include the pricing assumptions and failed controls. Run `python3 -B ratios.py --premium 2` for a sensitivity check. Running this script makes no model calls.

## Why these controls exist

- [SWE-bench Verified](https://openai.com/index/introducing-swe-bench-verified/) motivates preserving existing behavior alongside the new failing case. [OpenAI's grader audit](https://openai.com/index/separating-signal-from-noise-coding-evaluations/) motivates calibrating failures and allowing alternative correct implementations.
- [Anthropic on agent evaluation](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) distinguishes consistent results from success given several chances. Count retries and judge outcomes independently.
- [ThePrimeagen's Oligarchy at Omarchy](https://omarchy.org/news/2026/09/theprimeagen-joins-omarchy-core/) tests experiences from a clean virtual machine. For these local APIs, use fresh directories and check externally visible calls and committed state. Use disposable VMs for untrusted code or system changes.
