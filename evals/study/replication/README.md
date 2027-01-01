# Can reusable verification make repairs cheaper? A 96-session comparison

**Hold the push.** Keep the dependency and startup safeguards on experimental. The revised project checks caught a previously missed integration failure and discovered every added test file. The revised writers saved about 3% per attempt, but delivered five fewer repairs with strong regression tests in the corrected replay. The sample does not establish a reliable quality or cost improvement for the bundle.

We ran 72 independent repairs and 24 verification setups on Sol medium. Both versions of Forge faced the same 12 tasks, including three new ones. All 96 attempts completed, stayed within the observed edit scope and showed the assigned guidance in tool output. No retries, exclusions or substitutions. These are 36 matched repair pairs and 12 matched setup pairs. The 12 distinct tasks limit what we can infer from repetition.

## Repairs

A behavior pass requires working code and a regression that fails before the fix and passes afterward. **Full credit** also requires tests that accept a valid alternative and detect all three planted defects.

| Measure | Baseline | Revised |
| --- | ---: | ---: |
| Original behavior | 36/36 | 36/36 |
| Original full credit | 25/36 | 21/36 |
| Original detections, two suites unscored per side | 93 | 88 |
| Behavior after the [parser correction](#reference-parser-correction) | 34/36 | 33/36 |
| Full credit after correction | 25/36 | 20/36 |
| Detections after correction | 99/108 | 94/108 |
| Full credit excluding the parser entirely | 24/33 | 20/33 |
| Tasks earning full credit in all three corrected rounds | 5/12 | 3/12 |

Original full-credit pairs had five wins, nine losses and 22 ties for the revision. The corrected comparison had four wins, nine losses and 23 ties. Excluding the disputed task still leaves fewer full successes, with just 1.31% less spend and 1.77% less time per attempt. This is a reason to hold promotion. Variation across rounds is too large to blame any one instruction.

| Corrected results by task family | Behavior before → after | Full credit before → after |
| --- | ---: | ---: |
| Familiar small repairs | 9/9 → 9/9 | 7/9 → 3/9 |
| Linked service backlog | 18/18 → 18/18 | 14/18 → 13/18 |
| Unseen museum planner | 7/9 → 6/9 | 4/9 → 4/9 |

The new tasks exercised accessible route selection, a constrained itinerary and streaming label parsing. Each of the 18 new submissions passed 120 valid examples against an independent oracle. **Five of six parsers read beyond an already invalid prefix.** All six writers' tests caught the three original seeded defects on the corrected control. This is a concrete blind spot in the original fault set. The stronger invalid-input check now ships with the evaluator.

All six full builds per side passed the original checks. On each side 81/81 alternate service assemblies and 27/27 museum assemblies passed. These shared submissions demonstrate compatibility on the exercised paths. Neither version reproduced the previous broken build naturally. When we [reran all six museum assemblies](assembly_replay.csv) with the stronger independent check, just one baseline assembly and no revised assembly passed. Only the parser failed. Including the unchanged service results, that leaves 4/6 baseline builds and 3/6 revised builds passing. These failures reflect the same five parsers counted above.

## Speed and cost

Cost is weighted token usage. Times are summed CLI session seconds. Both comparisons use every attempt in the group.

| Work | Cost change | Time change |
| --- | ---: | ---: |
| Repairs only | −3.49% | −3.23% |
| Setup only | +19.57% | +22.58% |
| All sessions, one setup per three repairs | +4.86% | +5.30% |
| Repair spend per corrected behavior pass | −0.57% | −0.30% |
| Repair spend per corrected full success | +20.64% | +20.96% |

Repair totals moved from 12,403,157 to 11,970,210 units and from 1,383.22 to 1,338.52 seconds. Median time went from 38.10 to 37.22 seconds and maximum from 50.99 to 47.43. The revision cost less in 22 of 36 pairs and ran faster in 22. By round, cost moved −7.52%, −1.67% and −0.98%. Time moved −4.60%, −0.86% and −4.09%. Corrected full successes went from 9 to 4, 6 to 7 and 10 to 9 respectively.

At these mean rates, one setup plus one repair costs 11.04% more and takes 12.18% longer. Reuse would need about ten similar repairs to break even on spend and eleven on time. At twenty the projected savings are only 1.68% and 1.45%. This extrapolation assumes unchanged quality, ignores rework and excludes gate execution. A short synthetic session cannot establish savings on a day-long backlog.

## What the project checks actually caught

We ran every submitted repair and its tests through both versions' project checks on disposable copies. The same set of 72 submissions had 67 accepted behaviors and five confirmed parser errors after correction.

| Offline outcome | Baseline checks | Revised checks |
| --- | ---: | ---: |
| All three planted faults caught with writer tests present | 70/72 | 72/72 |
| Confirmed parser errors rejected | 0/5 | 1/5 |
| Accepted submissions rejected | 6/67 | 4/67 |

Both sets demanded a specific exception for a missing iterable in four billing implementations. The ticket specifies invalid rows and assumes an iterable. Treat those rejections as disputed. Baseline checks also rejected two valid database updates by assuming an insert must happen first. The revised checks allowed both.

In the exploratory replay, baseline repairs with revised checks accepted 33 of 34 valid submissions and rejected one of two invalid ones. Revised repairs with revised checks accepted 30 of 33 valid submissions and let all three invalid ones through. These results reuse the same setups. For the **next comparison**, keep the earlier writer guidance, apply dependency reporting only to concurrent assignments, and reuse calibrated project checks. Measure that combination on fresh tasks before changing defaults. Include at least one unseeded boundary probe per high-risk contract.


## Reusable project checks

Each task got one fresh setup on each version of Forge. Use the same outcome when comparing the two sides.

| Setup measurement | Baseline | Candidate |
| --- | ---: | ---: |
| Passed on the frozen reference and its restoration | 12/12 | 11/12 |
| Passed both and caught all three seeded faults | 11/12 | 11/12 |
| Passed both and caught all three after correcting the reference | 11/12 | 12/12 |
| Found a new failing regression file and its passing replacement | 11/12 | 12/12 |
| Blocked a deliberately broken application import | 11/12 | 12/12 |
| Stopped the broken import before invoking the reporter | 0/12 | 11/12 |
| Total weighted units | 7,042,196 | 8,420,533 |
| Sum of elapsed seconds | 683.52 | 837.85 |
| Median seconds | 58.24 | 67.60 |
| Slowest session | 71.39 | 100.08 |

The candidate spent **19.57% more** and took **22.58% longer** to generate verification, above the 10% investigation threshold. Only two paired setups cost less and three finished faster. These observations include creating and trying the driver, plus setup guidance. They do not isolate which prompt or action consumed the difference. Reuse an accepted setup. Repeat calibration only when the contract or discovery changes.

On the earlier broken combination, all six candidate bulletin gates rejected the assembled service. Five stopped in startup. The sixth loaded only the dispatch and access components and relied on the broader suite. The baseline missed one because it only tested the billing module. All twelve accepted each of the two edits when installed alone. Both versions caught the malformed billing and replication inputs in the corresponding targeted replays. Only the candidate replication gate allowed the valid direct update. The earlier check assumed updates always try an insert first.

## What Forge now enforces

- Workers receive concurrent write scopes. The lead can give `phase collect` the new dependencies and observed test IDs reported by each worker. A dependency on a concurrent owner invalidates the wave. The coordinator retains newly required cases through verification and later waves. The worker experiments use isolated assignments, so they do not measure how often a real lead will report the right dependency. The coordinator tests exercise the enforcement.
- Parallel execution needs a distinct registered startup check. Preview checks its declaration. The assembled checkout runs it before focused and full verification. A failed startup blocks the reporter and the review evidence. A configured solo gate runs the same startup. Legacy standalone gates still work. Forge cannot tell from a command name whether it exercises the right application boundary.
- Setup now calls for an actual discovery probe and a valid alternative implementation. The runner checks required case IDs. The probes here tested the resulting drivers independently. A green report alone cannot demonstrate calibration or the correctness of a test's assumptions.

To isolate the runtime cost of startup, we toggled only that setting in the same revised checks. In 192 local executions the healthy runs took 8.16 seconds in total with startup versus 7.50 without (+8.78%, about 14 ms extra per run). Runs with a broken import took 3.59 versus 5.46 seconds (−34.12%). All 48 broken runs failed in each condition. With startup, 44 stopped early. The broader suite already caught the fault in these revised drivers. This experiment measures earlier detection on these fixtures. It does not isolate the cost of generating the checks.

## Reproduction and scope

The [earlier 66](../backlog/README.md) compared two older Forge versions. Here the candidate from that study is the baseline. Compare changes **within this experiment** using the same driver and model on both sides. The older study had no setup baseline. Its raw totals cannot establish improvements in this one.

We froze the behavioral guidance before writing the three new tickets. A pre-run compatibility test found that a preview was requiring local files that only exist later. We moved validation of those files back to the review checkout and reran the suite. No trial started before both kits and the tasks were frozen. The application fixtures are synthetic and contain no workplace data. The new cases are an initial test of transfer. Future tests should rotate in other projects.

| Input | Design |
| --- | --- |
| Forge | `5f3fa7a` before, `ed449d6` after. Both include the previous regression guidance. |
| Sessions | 96 fresh ephemeral Codex CLI sessions requesting GPT-6.2 Sol medium. At most three concurrently. A 210-second deadline per attempt. No follow-up or reissue for a poor technical result. |
| Work | 12 tasks × two revisions × (three repairs + one setup). Three familiar small repairs, six [bulletin service](../backlog/tickets) tickets and three previously unseen [museum planner](../tour/tickets) tickets. |
| Order | First writer round, setup round, then two more writer rounds. Flip which revision goes first by task and round. Reverse task order in the setup and second writer rounds. See [schedule and calculator](../replication.py). |
| Context | Each writer receives a broken owner and working neighbors. Each setup sees a working reference and the contract. No shared conversations, grading outputs or earlier results. Workspace-write, user config ignored, memory reads, subagents, web and optional integrations disabled. Inspect commands, input hashes and changed files. Separate directories alone do not prevent cross-directory reads. |
| Quality | Acceptance requires a completed in-scope attempt, public and independent checks, and a new regression that fails on the starter and passes after repair. Full credit additionally requires the writer suite to pass the alternative control and catch all three single faults. Unscored suites earn no full credit. Setup acceptance requires clean and restored passes with current evidence. Fault detection, discovery, startup and assembly are separate measurements. |
| Promotion | A new material miss or unsound evidence blocks rollout. Investigate overhead above 10%. This is a descriptive paired experiment. Repeated tasks, fault exposures and local replays are correlated. |

Use the [study environment](../README.md). From `evals/study` run `python3 -B replication.py` for paired metrics and `python3 -B -m unittest discover` for offline checks. Use `python3 -B replication.py --mode corrected` for the stronger checks, gate comparisons and reuse estimates. Use `--mode exclude` to omit the parser entirely. These commands need no model. For the exact initial inputs, use the study driver and fixtures at `5bc3a27` with the two pinned Forge versions. The current driver includes the corrected control. For a new agent run, stage a fresh directory per row using the pinned kit and [the same prompts](../READINESS.md). Set `--setup` only for gate setup. For bulletin and museum repairs substitute the ticket module for the two editable production files. Keep the grading assets private. Review generated commands and files in an isolated environment before execution.

```sh
python3 -B study.py prepare paths /tmp/route-repair --host codex --kit /path/to/pinned-kit
python3 -B study.py prepare paths /tmp/route-gate --host codex --kit /path/to/pinned-kit --setup
python3 -B study.py grade paths /tmp/route-repair --execute
```

**Time and usage.** Use final cumulative usage counters, including failed attempts. Weight a fresh input token at 20 units, a cached input at 1 and an output at 100, following the [original comparison](../RESULTS.md#measurement-and-limits). Report the percentage change of aggregate units and wall seconds per attempt. Cost per accepted result divides total measured spend by accepted submissions. Seconds run from launching the CLI through process exit, including startup. Sums across concurrent jobs describe total session time. They exclude evaluation management, offline grading, human review, waiting for a person and later rework. These measurements cannot predict Claude spend, production outcomes or end-to-end time for a long backlog.

### Reading the evidence

- [Trials](trials.csv) record role, case, arm, approved file scope, completed host call, instruction visibility, wall seconds, token buckets, behavior, fault detections and offline replay times. Instruction visibility means the guide appeared in tool output. It cannot establish compliance. No raw transcripts, machine paths or private project code are included.
- [Builds](builds.csv) recombine the production files delivered for the same application, arm and round. Use `backlog.lab.integrated` with the submitted directories. Each build runs the smoke test, user journey, every independent ticket check and each writer suite. The extra column records the existing worker-overlap replay or the museum differential tests. [Service combinations](backlog_mixes.csv) try all access, reservation, lease and publication submissions within each arm. [Museum combinations](tour_mixes.csv) try all route, parsing and visit submissions. These are deterministic replays, not fresh agents.
- [Gate probes](probes.csv) add an isolated new test file, verify the intentional failure, switch the assertion to a pass and check the observed count increases. Separately, break the assembled application entry point with an unavailable import. A reporter can catch this even if startup misses it. Check the failure message and restore the good entry point. The [same-driver timing study](timing.csv) removes only the startup key on disposable copies and alternates order across four repetitions of each outcome.
- [Cross-checks](cross.csv) install each of the six repairs per task into both generated gates with the writer tests alongside. Discovery is up to the reporter. Run the submission, working reference, three independent faults and restored reference. Count disagreements on the submission separately from sensitivity on the controls. [Historical replays](prior.csv) substitute previously observed synthetic changes into the new bulletin gate installations, including a valid direct update, malformed inputs and two individually passing but incompatible edits. Original model output is not bundled. A minimal version of the dependency failure lives in [the offline tests](../test_backlog.py).
- The supplemental [museum oracle](../tour/oracle.py) checks 120 deterministic small examples per algorithm. It enumerates simple paths and feasible subsets and generates escaped streams from known labels. [Oracle results](oracle.csv) substitute one writer at a time into working neighbors. These checks cover valid inputs. They complement the separate invalid-prefix replay.

### Reference parser correction

The setup reference used an incremental UTF-8 decoder. It could request another block after an unsupported multibyte escape or a prefix that can only encode a surrogate. The ticket requires immediate rejection once a block establishes invalid input. Baseline writer r07 exposed this weakness. A candidate setup also rejected the defective reference for a legitimate reason. We left the staged applications, session outputs and initial scores untouched. The original fixtures are at `5bc3a27`.

The [second pass](prefix.csv) fixes only the control, reruns each writer suite against that control and its three faults, then checks every submitted parser against the new invalid prefixes and valid neighbors. The [setup replay](prefix_gates.csv) tests the unchanged gates on the corrected control and faults. Use the corrected reference for the other offline gate comparisons. The original registrations and implementation submissions have not been patched. Report both results and a comparison excluding this task. The primary sample deliberately preserves the original errors so a grader correction cannot silently rewrite the experiment.
