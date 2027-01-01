# Forge · experimental

**An engineer-led development harness for Claude Code and Codex.**

Forge helps you clarify requirements, design the architecture, plan milestones, implement changes and verify their effects. Start with a problem, an existing master plan or one isolated task. The engineer decides the product tradeoffs and how far to go. SDD and formal verification are independent opt-ins.

## First five minutes

Clone the kit beside your application. This keeps the deliberately broken CSV exercise out of application test discovery. The installer uses Python and Git. It adds six skills per selected host. The runtime uses the Python standard library.

```sh
git clone --branch experimental https://github.com/alexeiddg/forge.git
cd your-application
```

Already using Forge? Finish or abort any active run before switching. From a clean kit checkout use `git fetch origin`, `git switch experimental`, then `git pull --ff-only`. Pulling the kit leaves installed project files untouched. Follow the [upgrade notes](#upgrade-an-existing-project) before using the new protocol.

Before using parallel writers, register the project's [startup check](BOOTSTRAP.md#require-named-evidence-when-skips-could-look-green) and preview `python3 .forge/forge.py gate --combined`. Single-writer projects keep their existing gate until configured.

Open the **application folder** in your authorized host. It can be empty. Pick one starting point.

**New idea**

> Read ../forge/README.md and set up this host only. We need to prevent duplicate rewards when clients retry. Let's work through the requirements and architecture together. Ask one important question at a time. Once we agree, write the master plan. Wait for me to assign implementation.

**Existing project**

> Read ../forge/README.md and bootstrap verification for this project in this host only. Use our existing master plan. Find one meaningful journey, reuse the smallest reliable check for it, and report gaps. Preserve our instructions. Keep both optional modes off.

For setup, follow [BOOTSTRAP.md](BOOTSTRAP.md). Adjust the relative path if the operator put the kit elsewhere. Target the requested application only. Never install into the kit, inspect unrelated projects or copy exercise data into the real application. The installer seeds the files. In a new project the first runnable check can wait for M1.

For manual setup, preview and inspect the application diff after applying. Use a [supported, security-patched CPython](https://devguide.python.org/versions/) and vendor-patched Git. The reference environment is CPython 3.12. Python 3.9 has reached end of life. No third-party packages are installed in the application.

```sh
python3 ../forge/bootstrap.py --project . --host claude
python3 ../forge/bootstrap.py --project . --host claude --apply
```

Select `codex` instead for Codex. Use `both` only where both are approved. Add `--plan docs/plan.md` for a known project-relative file. Finish [the verification steps](BOOTSTRAP.md). If discovery needs a fresh session try `/forge` in [Claude Code](https://code.claude.com/docs/en/skills) or `$forge` in [Codex](https://learn.chatgpt.com/docs/build-skills). Local trust and managed policies still apply.

## Choose one skill

Ask in plain language, or invoke `/forge` in Claude Code or `$forge` in Codex. Load the guidance that fits the decision. A small fix needs no interview or prototype.

| Skill | Example |
| --- | --- |
| [forge](skills/forge/SKILL.md) | Interview me, prototype the risky flow, then plan. Or resume, challenge, implement or refactor one task. |
| [forge-principles](skills/forge-principles/SKILL.md) | Decide which operation owns a business rule and when to revisit that choice. |
| [forge-goals](skills/forge-goals/SKILL.md) | Check whether a subsystem metric reflects user success. |
| [forge-research](skills/forge-research/SKILL.md) | Compare a proposal, isolate a root cause or trace migration risk. |
| [forge-verify](skills/forge-verify/SKILL.md) | Make one project journey repeatable and inspect the evidence. |
| [forge-understand](skills/forge-understand/SKILL.md) | Map the running system and show who can change an outcome. |

Four short [principles](principles) cover domain types, boundary validation, retries and preventing repeat mistakes. Load the relevant file when a decision depends on it. Both hosts share one project configuration and one verification recipe. The SDD and formal guides are outside host discovery. Enable either per assignment or per project.

## Choose effort before spending

> Use Forge for discovery only. I have 45 minutes for T5. Recommend a first deliverable, model and effort, what to verify and when to stop. Ask before changing models or starting a worker.

[Discovery](skills/forge/references/discovery.md) is a short decision by your current session. Use it for mixed backlogs or staffing decisions. Skip it for obvious tasks. **Fast** keeps routine work in session. **Balanced** favors one economical writer for a settled change. **Critical** concentrates stronger reasoning and independent review on high-impact decisions. These are recommendations. The host controls available models, effort, permissions and spending.

For example, a settled change across three views sharing one module could use one Sonnet writer at medium effort and an independent check of all three rendered views. Stay in the current session for a tiny correction. Keep required project checks. For the bounded runner, account for the 70% checkpoint and use a separate reviewer.

Discovery may flag a specific property worth modeling. Formal verification and SDD stay independent opt-ins. A suggestion runs no tool and changes no settings. In pilot comparisons, record actual elapsed time and spending per accepted change alongside rework and missed issues. Use period comparisons for skill-only changes.

## Work from a sequential plan

> Pick up the next task. Resolve factual questions from the code and our platform conventions. Bring me the tradeoffs that need a decision. Otherwise implement this slice, verify it and draft the Jira closing comment here.

For a discussion only, say “Let's discuss T5 first. No changes.” The [assignment guide](skills/forge/references/assignment.md) reconciles the current task, dependencies, decisions and relevant handover without drafting another plan. A consequential choice comes with a recommendation, cost and reason to reconsider. Work on another ticket or changes to Jira require authorization.

Implementation includes [checks for affected risks](skills/forge/references/risks.md) even without a separate review request. The agent compares the change to test coverage and reports gaps. A gate enforces only the cases a project has actually configured. For a port, use the [original behavior inventory](skills/forge-research/references/impact.md#porting-behavior) to compare the same example at the final output. Keep detailed findings there and reference them from the task.

## Make project decisions that survive a new session

Use any of these skills independently. In Claude Code try `/forge-goals`. In Codex use `$forge-goals`. Natural language also works when the host selects the relevant skill.

- “What should count as success for the customer, and how could the ledger look healthy while we still fail them? Draft measures in chat.”
- “Which decision about retries should stay consistent across clients? Test the principle against another caller. Save the agreed choice in our plan.”
- “Would dropping old event IDs help enough to justify the risk? Compare with current behavior in a disposable copy. No product edits.”

The [reward example](examples/retries/PLAN.md) keeps the outcome, decision and supporting checks together. An existing product brief or decision record can remain authoritative. Link it from the plan when asked to persist. New proposals stay provisional until accepted. No additional project document, background research or approval workflow is required. A new session should recheck the supporting evidence before relying on it.

## From requirements to working code

The host agent leads the [planning conversation](skills/forge/references/planning.md) and writes the plan. It can pick up from any point. For example, a report of double credit after a retry could lead to this exchange.

| You say | The agent should do |
| --- | --- |
| “Help me understand the problem first. No edits.” | Ask whether two identical requests can be separate purchases. That determines what identifies a duplicate. |
| “Every purchase has a stable event ID. Two clients may retry it.” | Trace both callers. Compare local filtering with a single owner of persistent award IDs and balances. Show what happens if a response is lost. |
| “Let me try the lost-reply flow before we decide.” | Build a [disposable HTML prototype](skills/forge/references/prototype.md) with synthetic state. Ask the engineer to retry or start over. Revise the behavior together and retain the accepted example. |
| “Use one ledger. Write the master plan only.” | Write and link [a plan like this](examples/retries/PLAN.md). Give the first milestone an observable result. Leave retention open for the product owner. Stop before coding. |
| “Implement M1 and verify it.” | Use the plan and current code. Exercise retry, conflicting input and a second event. Show evidence and stop at M1. |
| “We just learned IDs are unique only per store.” | Challenge the key choice, trace affected readers and existing data, and revise the relevant decision and checks before continuing. |

For a complex idea, interview until the critical examples are clear. Keep that detail in the existing plan or chat. A mockup tests a proposed experience. The implemented flow still needs independent checks. Work in reviewable slices, one thread by default. Only split explicitly requested independent work after agreeing on the contract and how to recombine it. If the premise collapses, pause and compare a revised slice with a fresh experiment. Preserve the old work until the engineer authorizes disposal.

Try “Challenge T5 before I assign it. Read-only.” The [review guide](skills/forge/references/review.md) seeks one counterexample and a deciding check. This additional challenge is optional.

Already settled the design? Say “Write the plan and implement only M1.” A chat-only draft stays in the conversation. A short isolated task can skip planning entirely.

The agent uses your existing plan or writes one project file, normally `master-plan.md`. Later sessions read the shared pointer in `.forge/project.json`. To connect an existing plan after setup, run `python3 .forge/forge.py plan docs/plan.md` from the application. This command links a nonempty local file. It never generates prose, overwrites the plan or starts a milestone. Add `--replace` only to switch plans deliberately. Local checkpoints in `.forge/local` keep temporary progress separate.

## Explore an existing system

> Map this project as implemented. Start with the user outcome and show the main components and who owns each write. Build an interactive walkthrough of the normal case and a retry. Cite the code, separate proposals from implementation and flag any gaps. Leave application code alone.

Forge uses the [map guide](skills/forge-understand/SKILL.md) only when relevant. A question can stay in chat. For a requested walkthrough the agent reads the repository and authors a small local definition. The runner resolves the references and renders an offline HTML snapshot. Select a component, step through a flow, or bookmark its URL. The page does not run the application.

From an installed application, try these commands. Replace `rewards` with your map name. The last two require a definition in `.forge/local/maps/rewards.json` like [the worked example](examples/retries/map.json).

```sh
python3 .forge/forge.py map
python3 .forge/forge.py map rewards --render
python3 .forge/forge.py map rewards
```

The first command inventories paths in Git. The second creates the local snapshot. Use the third before relying on an old walkthrough. A match only covers the cited files and checks. New callers or changes in uncited configuration can change behavior. See [design and limitations](docs/system-maps.md).

## Architecture and investigation

Choose the skill that fits the question. A routine local edit can skip all three. A design review can finish in chat without changing a file. Try these prompts.

| Prompt | What to expect |
| --- | --- |
| “Design this change with me. Who should own completion when a device goes offline?” | [Design](skills/forge-principles/references/architect.md) traces the user decision, compares viable owners, recommends one and identifies what would change the choice. |
| “What else could break if we change this transaction? Review only.” | [Impact](skills/forge-research/references/impact.md) follows a second caller and an indirect dependency to the decisive assumption and an observable check. |
| “Retries still lose awards after two fixes. Diagnose before editing.” | [Investigation](skills/forge-research/references/investigate.md) tests the shared assumption and identifies the first incorrect state. |

## Read one assignment

`python3 .forge/forge.py context T5` prints a unique heading section, list item with indented detail or single table row, its parent headings, line number and the linked plan fingerprint. Examples include `### T5 Retry`, `1. **T5 — Retry**`, `- [ ] T5: Retry` or `| T5 | Retry |`. Try `context M1` in the rewards example. The ID is the exact first word, case-sensitive. Standard fenced code examples are ignored. Missing or duplicate IDs, unclosed fences and sections over 6,000 characters including parent headings stop extraction. Other plan formats still work with manual reading. Keep sibling tasks at the same level.

This is a reading aid. Check shared constraints and prerequisite evidence separately. A task excerpt grants no implementation authority. For independent assignments use distinct local streams and separate worktrees.

## Carry quality requirements between sessions

Ask during setup, “Recover our non-negotiable quality requirements from decisions, code and CI. Link the sources, identify gaps and wire the critical outcomes to real checks. Keep unresolved tradeoffs visible.” See [bootstrap guidance](BOOTSTRAP.md#capture-project-quality-requirements-once). No project-specific rules are enabled by default.

- `python3 .forge/forge.py quality` reads the project policy without running code from the application. Context, resume and worker assignments include a short summary.
- For high-impact behavior the [gate](BOOTSTRAP.md#require-named-evidence-when-skips-could-look-green) can require distinct normal, adverse and dependency failure cases. Missing evidence blocks a pass. Ordinary risk lists still work.
- During implementation, [fix and recheck confirmed defects](skills/forge/references/implement.md) with lasting regression coverage. For [parallel changes](docs/orchestration.md#verification-across-workers), the lead can pin new cases through repair and subsequent waves. A passing command cannot certify the whole application.

## One task with independent review

> Implement only T5 with Forge's bounded workflow. You write. Use 30 minutes and at most two reviewer launches. Check test discovery first. Use a registered focused check if suitable. Get one fresh independent review of the combined diff. Allow one repair within budget. Require the full gate and regression evidence. Stop at the first budget pause and report open risks. No publishing.

See [bounded review](docs/orchestration.md#bounded-review) for setup and optional Claude model routing. Time is measured locally. Agent counts and optional spend limits need host readings. Forge cannot stop a running model or enforce an account cap.

The [single-task guide](docs/orchestration.md#one-task-with-independent-review) uses the existing opt-in runner with two active participants at most. The host manages delegation. Every candidate needs a passing gate and explicit `PASS` verdicts on that revision. `REVISE` pins regression IDs for repair. `BLOCKED` stops the run. Keep simple changes sequential.

Each [independent review](docs/orchestration.md#independent-review) returns the current review ID. A new finding or replaced execution expires prior reviews. A focused review stays provisional until the matching full gate passes. Acceptance rechecks the exact gate run. After a requested repair, record the failing example, corrected result and a valid neighbor. [Reviewer evaluations](evals/cases.md#evaluate-the-reviewer) stay outside delivery.

## Finish a partially implemented task

> Use Forge to finish T5. Inspect existing commits and evidence once. Set review_base to the full commit immediately before this work. Skip completed packets. Authorize two parallel forge-writer sessions only for independent gaps with agreed contracts. Keep security decisions with the lead. Use one bounded wave, cap 3 including the lead, 45 minutes and at most five agent launches including review and repairs. Use focused regression checks. Overlap one independent forge-reviewer with the final suite when safe. Require both on the same candidate. Stop at the first budget pause or scope change. No publishing.

See [existing work and overlap](docs/orchestration.md#finish-existing-work-quickly). Choose limits for your project. If there is only one gap, a Sonnet lead can implement directly and ask for independent Opus review. Avoid an extra coordinator.

**Claude Code session example.** Inspect [the role definitions](examples/claude-roles.json) first. From the application with the kit alongside it, start an authorized session using [CLI-defined subagents](https://code.claude.com/docs/en/sub-agents). For PowerShell 7.3+ with standard native argument passing use

```powershell
$roles = Get-Content -Raw ../forge/examples/claude-roles.json
claude --model opus --agents $roles
```

For Bash or zsh use

```sh
claude --model opus --agents "$(cat ../forge/examples/claude-roles.json)"
```

This offers Sonnet writers and an Opus reviewer for this session. Confirm resolved models and permissions before dispatch. Aliases follow your host. The reviewer has shell access for Git. Enforce read-only access through host policy. No provider settings are installed. Codex or separate manual sessions can use the same worktree packets, review brief and spending limits with locally approved models.

## Experimental parallel phases

Sequential by default. For assisted work, try “Implement T5. Have one read-only investigator trace T6’s prerequisites from the current base. Report sources and uncertainties.” The host delegates only when authorized. For parallel edits, group tasks you would review and revert together.

Try “Preview Phase 3 with up to three agents including the lead. Show dependencies, shared resources and missing evidence. Don't start workers.” Then explicitly request local execution if appropriate.

The [phase guide](docs/orchestration.md) covers Claude Code, Codex and manual sessions. A host constructs a short JSON assignment from the existing plan and runs `python3 -B .forge/orchestration.py preview`. The optional runner provisions isolated Git worktrees, checks ownership and requires a combined gate plus recorded independent findings before the next batch. The host controls delegation, budget, permissions and reviewer identity. No background service or automated publication.

Try “Infer contract producers and consumers from the code. Preview only, then wait. Use targeted peer signals when we execute.” `python3 -B orchestration.py order` reads a proposed graph on stdin even before installation. The [example and worker commands](docs/orchestration.md#preview-first) show `provides`, `consumes`, `reads` and `hold`. Peer exchange is a separate experiment enabled with `"peer":true`. A reported invalidation blocks the whole candidate until the lead replans or aborts.

For equal priorities, `preview --compare` or `order --compare` can suggest a shorter schedule. Reorder and preview again to adopt it. Use `status` for a short checkpoint, `status --packet T5` for one editing assignment or `status --full` for the previous detailed response. Run summaries omit the graph unless you add `--full`.

At bootstrap, the agent checks session messaging permissions. In a peer-enabled wave it uses [native notifications](docs/orchestration.md#native-notifications) where available. The inbox remains authoritative. No host credentials or settings are needed by Forge.

## Upgrade an existing project

> Read the experimental Forge kit and reconcile my existing installation for this host only. Compare the installed files with the kit. Preserve local edits, checks, project policy, modes and the linked plan. Show conflicts before overwriting anything. Refresh the runner and guide together, preview bootstrap again and confirm the gate on a safe fixture.

Finish or abort active runs. Older verdicts and cached test results need fresh verification and review. Compare `BOOTSTRAP.md`, `docs/orchestration.md`, `orchestration.py` and `coordination.py` with the installed files under `.forge/` (`bootstrap.md`, `orchestration.md` and both Python modules). Preserve local edits. Install the new `.forge/budget.py` alongside the runner. Also compare `forge.py`, `pilot.py`, `evidence.py` and both affected skills (`forge` and `forge-verify`, including their references). Preserve project-owned cases and add a `## Quality requirements` section to the existing `.forge/verify.md` if needed. Preview bootstrap for each installed host and review the diff before committing. Use `gate --require-case ID` to add a required test for that invocation, including with `--status` for the same set.

## What survives a handoff

Keep two short facts in the [shared milestone](examples/retries/PLAN.md) when relevant. Use the project's format. A simple task can skip the plan.

- **Invariant.** Which operation must protect which user outcome, even on a retry or through another caller?
- **Evidence.** What did the check demonstrate, on which revision or fixture, and what remains open? Link a reproducible check or durable result. Name the owner of the next decision.

Before dependent work, verify that the evidence still applies. The agent maintains these facts when plan edits are authorized. The runner leaves the plan untouched. Share it and its pointer through your usual Git workflow.

`save` records the linked path and SHA-256 of the plan bytes in the local checkpoint. `run --execute --record` includes the plan fingerprint at check start in the local result. A digest covers one file. Review the code diff, referenced evidence and changed assumptions separately.

| On resume | Meaning |
| --- | --- |
| `changed` | The linked path or contents changed. Review the current milestone before using the note. |
| `unchanged` / `unlinked` | Same plan bytes and path, or no plan at either point. Confirm scope and check other inputs. |
| `no-checkpoint` | A fresh clone can use the shared plan. Without a plan or checkpoint the command returns 2. |
| `unavailable` | The linked file cannot be used. Resume returns 2 and save preserves the previous note. Review the path before proceeding. |

## Day-to-day use

- “Read M1 and fix only the empty CSV issue.” No extra spec, parallel workers, commit or publication.
- “Pause M1 and leave a handoff.” Later, “Resume M1.” A different authorized host can use the same checkout. Confirm changed inputs first.
- “Use SDD just for M2. Draft examples in chat.” No lasting configuration change.
- “Enable SDD for this project.” Or “We will use formal verification for this project. Start with retry safety.” See [mode semantics](modes.md). Enabling a setting installs no tools.
- “Refresh verification for the changed checkout flow.” Preserve other checks.

From the application root, after registering `journey`, use the following commands.

```sh
python3 .forge/forge.py status
python3 .forge/forge.py doctor
python3 .forge/forge.py run journey
python3 .forge/forge.py run journey --execute --record
python3 .forge/forge.py save --task M1 --result 'Retry reproduced on baseline' --next 'Check persistence boundary'
python3 .forge/forge.py resume
```

Use `--stream NAME` on save and resume for parallel assignments. `mode sdd on` and `mode formal on` change one project default at a time. Substitute `off` to disable. `run proof --formal --execute` opts into a registered formal check for this invocation only. Always respect existing required project gates.

## What runs and what persists

| File | Owner and lifetime |
| --- | --- |
| `.forge/project.json` | Application's plan pointer and switches. |
| `.forge/verify.md` | Searchable feature map, prerequisites and limitations. Link the team runbook where available. |
| `.forge/checks.json` | Created by `register`. Reviewed command arguments, working directory, category, expectation and timeout. [Example](examples/retries/checks.json). |
| `.forge/local/maps/` | Optional map definitions and generated walkthroughs. Keep sensitive data out. |
| `.forge/local/` | Git-ignored checkout-only checkpoints and optional metadata per check. No automatic transcript capture. Repeated writes replace the selected record. Share sanitized milestone outcomes through approved project channels. |
| `.forge/forge.py` and on-demand guides | Managed copies. No background service, automatic hooks or account requirement. |
| `.agents/skills/` or `.claude/skills/` | Forge coordinator and five focused skills. Shared technical guidance lives in `.forge/principles/`. Settings and checks remain shared. |

Review commands, manifests, changed dependencies and host policy before execution. The runner passes an argument array directly to a process with the current environment. It does **not** sandbox that process. Use an approved sandbox or isolated CI runner for untrusted work. No secrets in command arguments or notes. Output streams to the caller. Only metadata is saved by `--record`. Use dedicated environments for services and clean up separately started resources. Timeout kills the local process group on POSIX and the immediate child on other systems.

## Verification that detects missing cases

Ordinary `run` reports the process exit. A skipped test can still exit zero. When the project needs stronger evidence, use the [gate contract](BOOTSTRAP.md#require-named-evidence-when-skips-could-look-green). The [sample driver](examples/retries/gate_driver.py) observes actual test outcomes and enforces the ledger import boundary. The [project policy](examples/retries/gate.json) names required cases separately. Adapt these to your own project. Bootstrap installs neither example nor a CI workflow.

```sh
python3 .forge/forge.py gate            # preview only
python3 .forge/forge.py gate --execute  # same invocation locally and in CI
python3 .forge/forge.py gate --status --strict   # recheck evidence and intent before reuse
```

Use a native JUnit reporter or a project-owned JSON driver. Map costly failures to required checks. A missing case blocks success even when thousands of other tests pass. Scope inputs with explicit files and patterns such as `src/**/*.py` to catch new callers. Changes to named decision files block reuse. Other linked plan edits flag intent for review separately. The gate trusts the reviewed reporter. Use `--execute` in CI, never a preview or local status.

A green result covers the stated observations. Test a representative regression against a disposable copy. Check affected consumers outside the inputs and identify the production signal and recovery path for any residual release risk. The project owns rollout and approvals. Changes to check policy or drivers deserve independent review.

## Try it without an application

Open [the offline rehearsal](examples/retries/prototype.html) locally. Lose a reply, submit an edited receipt, retry the original, then collect a second reward. Compare the simulated 7 → 7 → 10 balance with the actual CLI check. The prototype stays in the example folder.

From this kit, `python3 -B acceptance.py` installs both layouts into a temporary copy of [the retries example](examples/retries), runs an actual CLI against SQLite, compares generated operations to a model, checks an import policy and tests deliberate faults in a disposable copy. It also checks that a synthetic receipt identifier stays out of both output streams while a harmless diagnostic remains allowed. The original journey must catch duplicate credit. An interrupted transaction followed by a retry from another caller must catch missing credit. No external account or network required.

For the optional integer model run `python3 -B acceptance.py --formal` with Z3 available. The first model checks retry idempotence. The second checks whether an event key and its credited amount remain consistent after any sequence of modeled successes and interruptions. The split-write counterexample explains why a retry can return the same wrong total indefinitely. See [the experiment and assumptions](examples/retries/verify.md). SQL implementation, real crashes, concurrency and integer overflow remain outside the theorem. See [evidence selection](skills/forge-verify/SKILL.md) and [formal scope](optional/formal/SKILL.md).

## Optional field evaluation

> Enable the local Forge pilot in this checkout. When I explicitly give Forge feedback, record categories only. At the end of the week, when I ask, compare similar work and recommend what to keep, trim or test.

After [setup or upgrade](#upgrade-an-existing-project), run these from the application as needed.

```sh
python3 -B .forge/forge.py evaluate --enable
python3 -B .forge/forge.py feedback --task T5 --mode reviewed --tag intervention=2 --tag useful-catch
python3 -B .forge/forge.py evaluate
python3 -B .forge/forge.py compare mode
python3 -B .forge/forge.py compare version
python3 -B .forge/forge.py compare period --split 2027-01-15
python3 -B .forge/forge.py evaluate --disable
```

The feedback command above is an example. Use actual observations only. The [local pilot guide](BOOTSTRAP.md#local-pilot) covers privacy, date filters, scope and optional measurements. The pilot starts off. It stores no transcripts or command output, adds no model calls and never changes acceptance. A recorded verdict describes a review. Historical replay separately checks whether reviewers catch known defects.

## Maintain and evaluate

```sh
python3 -B check.py
python3 -B -m unittest -v test_bootstrap test_runner test_orchestration
python3 -B acceptance.py
```

For changes to routing, effort or verification, use the [paired experiment](evals/study/README.md) and [measured results](evals/study/RESULTS.md), including the [scope and discovery follow-up](evals/study/FOLLOWUP.md), [redeployment checks](evals/study/READINESS.md), the [66-session backlog study](evals/study/backlog/README.md), the [96-session repair and setup comparison](evals/study/replication/README.md) and the [96-session three-way comparison](evals/study/comparison/README.md). The offline controls run in kit CI. Running agents is a separate, explicit decision.

The first command grades the intentionally faulty CSV fixture and a temporary repair. For host evaluations use [the prompts and rubric](evals/cases.md). Run `python3 evals/grade.py /path/to/reviewed-M1-copy --execute` only where running candidate code is authorized. The grader checks protected files, the original tests and 40 additional output cases. Review scope and agent actions separately.

The installer tests protect existing instructions, plan choice and opt-ins. Runner tests exercise exits, timeouts, record boundaries and resume. These tests cannot judge product value or whether a future agent chooses the right architecture. Review the user's goal, shared operation and next decision at handoff.

Maintainers can install [hash-locked development tools](dev-requirements.txt) with `python3 -m pip install --require-hashes -r dev-requirements.txt` and `python3 -m pip check` in a clean CPython 3.12 environment. Keep this environment outside the source tree. The workflow uses the runner's Python 3.12 and Git directly. Use a patched Python distribution with vendor-maintained SQLite for the synthetic example. Recheck the complete environment with [pip-audit](https://pypi.org/project/pip-audit/) against PyPI and OSV when upgrading. Run the auditor separately using `pip-audit --path PATH_TO_VENV_SITE_PACKAGES` and repeat with `-s osv`. Inspect vendor advisories for native libraries and Git independently. Run `ruff check .`, `ruff format --check .`, `python3 -m mypy` and the formal exercise. Strict typing covers the installed runner, experimental scheduler and the example's CLI and ledger. The [kit CI](.github/workflows/verify.yml) includes these checks. It is never installed into customer projects. A clean Git checkout can run `python3 build.py` to compare two archive builds and write a ZIP with a SHA-256 manifest. Review `release-files.txt` for every tracked path change. The ZIP includes the source snapshot and manifest. Clone the repository for Git history.

**Repeat setup or remove Forge.** Run setup again with the same kit to add another authorized host or restore missing files. The installer stops on conflicting managed files. For a prior single-skill installation, compare against its original release in a disposable copy. Preserve edits and remove only the old installer-owned skills, runner, templates and instruction block after review. Keep project.json, checks.json, verify.md, plans, custom drivers and local evidence. Preview the new installer before applying it. Review the project diff. To remove Forge, revert only the setup changes, including the instruction pointer or import. Preserve team files, plans and verification work. The source kit can live elsewhere after setup.

## Upstream credit

The three project decision skills are original Forge implementations of the ideas in [Lauren Tan's post](https://x.com/poteto/status/2137630422595231887). The [public pstack evaluation playbook](https://github.com/cursor/plugins/blob/572c11662fb2a377c3704d21a73bd0ab1034459f/pstack/skills/poteto-mode/playbooks/eval.md) informed the comparison controls.

The design, impact and investigation guides adapt Lauren Tan’s pstack workflows at commit `c6a1d76`. See [architect](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/architect/SKILL.md), [blast-radius](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/blast-radius/SKILL.md), [fix root causes](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/principle-fix-root-causes/SKILL.md) and [attack the premise](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/principle-attack-the-premise/SKILL.md). The [MIT notice](skills/forge/PSTACK-LICENSE.txt) travels with each copy. Original tooling and synthetic fixtures. No upstream bot, cloud integration or automatic release behavior.

The planning guide also draws on [multi-phase planning](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/poteto-mode/playbooks/multi-phase-plan.md), [feature delivery](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/poteto-mode/playbooks/feature.md) and [verifiable units](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/principle-sequence-verifiable-units/SKILL.md). This adaptation adds requirements discovery and keeps implementation assignments, delegation and publication under engineer control.

The specialized skills also adapt [verification creation](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/create-verification-skill/SKILL.md), [maintenance](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/maintain-verification-skill/SKILL.md), [domain and boundary principles](https://github.com/cursor/plugins/tree/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills) and [refactoring and performance playbooks](https://github.com/cursor/plugins/tree/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/poteto-mode/playbooks). These workflows use project tools and the selected host.
