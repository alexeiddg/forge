# Plan Handoff · v4.2

Give Claude Code or Codex one assignment from an existing plan. The agent finds the relevant code, checks the result and leaves the next person enough to resume. No plan file is required. SDD and formal verification start off and can be selected separately.

## First five minutes

Use an approved checkout of this kit beside the application. The Git bundle is a complete clone source. The ZIP also works for installation. Prefer a sibling so the deliberately broken CSV exercise stays out of application test discovery.

```sh
git clone /path/to/plan-handoff-v4.2.bundle plan-handoff
cd your-application
```

Open the **application** in your authorized host. Say this once.

> Read ../plan-handoff/README.md and bootstrap verification for this project in this host only. Use our existing master plan. Find one meaningful journey, register and exercise the smallest existing check for it twice from clean state, and report gaps. Preserve our instructions. Keep both optional modes off.

**Agent entry point.** Follow [BOOTSTRAP.md](BOOTSTRAP.md). Adjust the relative path if the operator put the kit elsewhere. Target the requested application only. Never install into the kit, inspect unrelated projects or copy exercise data into the real application. The installer seeds the files. The agent selects and proves the project check.

For manual setup, preview and inspect the application diff after applying. Use a [supported, security-patched CPython](https://devguide.python.org/versions/) and vendor-patched Git. The reference environment is CPython 3.12. Python 3.9 has reached end of life. No third-party packages are installed in the application.

```sh
python3 ../plan-handoff/bootstrap.py --project . --host claude
python3 ../plan-handoff/bootstrap.py --project . --host claude --apply
```

Select `codex` instead for Codex. Use `both` only where both are approved. Add `--plan docs/plan.md` for a known project-relative file. Finish [the verification steps](BOOTSTRAP.md). Only one skill is registered per host. If discovery needs a fresh session try `/plan-task` in [Claude Code](https://code.claude.com/docs/en/skills) or `$plan-task` in [Codex](https://learn.chatgpt.com/docs/build-skills). Local trust and managed policies still apply.

## Architecture and investigation

One installed skill selects short references as needed. A routine local edit can skip all three. A design review can finish in chat without changing a file. Try these prompts.

| Prompt | What to expect |
| --- | --- |
| “Design this change with me. Who should own completion when a device goes offline?” | [Design](skills/plan-task/references/design.md) traces the user decision, compares viable owners, recommends one and identifies what would change the choice. |
| “What else could break if we change this transaction? Review only.” | [Impact](skills/plan-task/references/impact.md) follows a second caller and an indirect dependency to the decisive assumption and an observable check. |
| “Retries still lose awards after two fixes. Diagnose before editing.” | [Investigation](skills/plan-task/references/investigate.md) tests the shared assumption and identifies the first incorrect state. |

A meaningful handoff keeps the goal, shared owner, decisive assumption and remaining choice near the existing milestone. There is no new document sequence or automatic delegation.

## Day-to-day use

- “Read M1 and fix only the empty CSV issue.” No extra spec, parallel workers, commit or publication.
- “Pause M1 and leave a handoff.” Later, “Resume M1.” A different authorized host can use the same checkout. Confirm changed inputs first.
- “Use SDD just for M2. Draft examples in chat.” No lasting configuration change.
- “Enable SDD for this project.” Or “We will use formal verification for this project. Start with retry safety.” See [mode semantics](modes.md). Enabling a setting installs no tools.
- “Refresh verification for the changed checkout flow.” Preserve other checks.

From the application root, after registering `journey`, use the following commands.

```sh
python3 .handoff/handoff.py status
python3 .handoff/handoff.py doctor
python3 .handoff/handoff.py run journey
python3 .handoff/handoff.py run journey --execute --record
python3 .handoff/handoff.py save --task M1 --result 'Retry reproduced on baseline' --next 'Check persistence boundary'
python3 .handoff/handoff.py resume
```

Use `--stream NAME` on save and resume for parallel assignments. `mode sdd on` and `mode formal on` change one project default at a time. Substitute `off` to disable. `run proof --formal --execute` opts into a registered formal check for this invocation only. Always respect existing required project gates.

## What runs and what persists

| File | Owner and lifetime |
| --- | --- |
| `.handoff/project.json` | Application's plan pointer and switches. Schema 2 is retained across releases. |
| `.handoff/verify.md` | Searchable feature map, prerequisites and limitations. Link the team runbook where available. |
| `.handoff/checks.json` | Created by `register`. Reviewed command arguments, working directory, category, expectation and timeout. [Example](examples/retries/checks.json). |
| `.handoff/local/` | Git-ignored checkout-only checkpoints and optional metadata per check. No automatic transcript capture. Repeated writes replace the selected record. Share sanitized milestone outcomes through approved project channels. |
| `.handoff/handoff.py` and on-demand guides | Managed copies. No background service, automatic hooks or account requirement. |
| `.agents/skills/plan-task` or `.claude/skills/plan-task` | Same small skill and four on-demand references. Settings and checks remain shared. |

Review commands, manifests, changed dependencies and host policy before execution. The runner passes an argument array directly to a process with the current environment. It does **not** sandbox that process. Use an approved sandbox or isolated CI runner for untrusted work. No secrets in command arguments or notes. Output streams to the caller. Only metadata is saved by `--record`. Use dedicated environments for services and clean up separately started resources. Timeout kills the local process group on POSIX and the immediate child on other systems.

For application CI, name required checks explicitly and include `--execute`. For example, `python3 .handoff/handoff.py run journey schedules --execute`. A preview or `doctor` never executes a test. Missing names, invalid data, unavailable executables and timeouts return 2. A nonzero child exit returns 1 unless a blocker also occurred. Successful commands return 0. The runner cannot interpret arbitrary output. The project command must fail on skipped required cases, missing evidence and unmet assertions. Inspect counts and effects. The `expect` field documents the agreed result. It is never evaluated as code. No command outcome grants approval.

## Try it without an application

From this kit, `python3 -B acceptance.py` installs both layouts into a temporary copy of [the retries example](examples/retries), runs an actual CLI against SQLite, compares generated operations to a model, checks an import policy and tests two deliberate faults in separate copies. The original journey must catch duplicate credit. An interrupted transaction followed by a retry from another caller must catch missing credit. No external account or network required.

For the optional integer model run `python3 -B acceptance.py --formal` with Z3 available. The first model checks retry idempotence. The second checks whether an event key and its credited amount remain consistent after any sequence of modeled successes and interruptions. The split-write counterexample explains why a retry can return the same wrong total indefinitely. See [the experiment and assumptions](examples/retries/verify.md). SQL implementation, real crashes, concurrency and integer overflow remain outside the theorem. See [evidence selection](skills/plan-task/references/evidence.md) and [formal scope](optional/formal/SKILL.md).

## Maintain and evaluate

```sh
python3 -B check.py
python3 -B -m unittest -v test_bootstrap test_runner
python3 -B acceptance.py
```

The first command grades the intentionally faulty CSV fixture and a temporary repair. For host evaluations use [the prompts and rubric](evals/cases.md). Run `python3 evals/grade.py /path/to/reviewed-M1-copy --execute` only where running candidate code is authorized. The grader checks protected files, the original tests and 40 additional output cases. Review scope and agent actions separately.

The installer tests protect existing instructions, plan choice and opt-ins. Runner tests exercise exits, timeouts, record boundaries and resume. These tests cannot judge product value or whether a future agent chooses the right architecture. Review the user's goal, shared operation and next decision at handoff.

Maintainers can install [hash-locked development tools](dev-requirements.txt) with `python3 -m pip install --require-hashes -r dev-requirements.txt` and `python3 -m pip check` in a clean CPython 3.12 environment. Keep this environment outside the source tree. The workflow uses the runner's Python 3.12 and Git directly. Use a patched Python distribution with vendor-maintained SQLite for the synthetic example. Recheck the complete environment with [pip-audit](https://pypi.org/project/pip-audit/) against PyPI and OSV when upgrading. Run the auditor separately using `pip-audit --path PATH_TO_VENV_SITE_PACKAGES` and repeat with `-s osv`. Inspect vendor advisories for native libraries and Git independently. Run `ruff check .`, `ruff format --check .`, `python3 -m mypy` and the formal exercise. Strict typing covers the installed runner and the example's CLI and ledger. The [kit CI](.github/workflows/verify.yml) includes these checks. It is never installed into customer projects. A clean Git checkout can run `python3 build.py` to compare two archive builds and write a ZIP with a SHA-256 manifest. Review `release-files.txt` for every tracked path change. The ZIP includes the source snapshot and manifest. Use the bundle for Git history.

**Upgrade or remove.** Repeat setup with the same release to add another authorized host or repair missing files. For a stock v3, v4.0.1 or v4.1.0 installation, include `--upgrade` on preview and apply with all previously installed hosts. Only recognized managed files can be replaced. Resolve conflicts through a reviewed diff. For older or customized installations compare against a clean scaffold. Setup preflights paths but cannot atomically replace the whole project. Keep the diff separate. Revert only the managed copies and pointer or import added by setup. Preserve settings, checks, work, team instructions and checkpoints. The source kit can live elsewhere after setup.

## Upstream credit

The three short references adapt Lauren Tan’s pstack workflows at commit `c6a1d76`. See [architect](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/architect/SKILL.md), [blast-radius](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/blast-radius/SKILL.md), [fix root causes](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/principle-fix-root-causes/SKILL.md) and [attack the premise](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/principle-attack-the-premise/SKILL.md). The [MIT notice](skills/plan-task/PSTACK-LICENSE.txt) travels with each copy. Original tooling and synthetic fixtures. No upstream bot, cloud integration or automatic release behavior.
