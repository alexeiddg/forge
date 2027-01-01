# Sixty-six sessions on a linked backlog

**Hold rollout. Keep the stronger regression guidance on experimental.** The new writers caught more planted faults. Two missed input validation and a third introduced a dependency that prevented the assembled service from starting. All 12 generated backlog checks caught the startup failure when run on the assembled code. That makes a combined check worth keeping even on a tight budget.

See the [96-session follow-up](../replication/README.md) for the next candidate and new tasks.

## Comparison with the 33 sessions

We doubled both roles from the [earlier study](../READINESS.md). This time 48 writers formed 24 matched pairs and 18 other sessions built project checks. All 66 had distinct session IDs, completed, saw their assigned guidance in tool output and stayed within the measured edit scope. No retries or discarded attempts. The original three tasks account for 18 sessions. The other 48 used six linked tickets in one synthetic Python and SQLite service. The sessions were short and independent. Integration happened afterward in a disposable local environment.

| Sample | Accepted before → after | Accepted and caught all three faults | Individual detections | Relative spend per attempt | Time per attempt |
| --- | ---: | ---: | ---: | ---: | ---: |
| Earlier 33 | 12/12 → 12/12 | 3/12 → 9/12 | 26/36 → 33/36 | −2.85% | +3.56% |
| Repeat of the three tasks | 6/6 → 6/6 | 1/6 → 2/6 | 12/18 → 14/18 | +13.76% | +1.62% |
| Six linked tickets | 18/18 → 16/18 | 9/18 → 14/18 | 45/54 → 50/54 | −2.11% | +2.45% |
| All 66 | 24/24 → 22/24 | 10/24 → 16/24 | 57/72 → 64/72 | +1.37% | +2.26% |

The comparisons above cover writers only. Both versions are Forge. The 66-session figures combine the two new groups, excluding earlier observations. On the full criterion, seven pairs improved and one regressed. On behavior alone two regressed and none improved. The earlier improvement was smaller on repetition. For example, revised stock fell from 4/4 fully sensitive suites to 1/2. Both new revised tariff suites missed the nested interval.

| Linked ticket | Accepted before → after | Full before → after | Main risk tested |
| --- | ---: | ---: | --- |
| Access | 3 → 3 | 2 → 3 | Mixed grants, revocation and invalid permissions |
| Reservation | 3 → 3 | 0 → 3 | Conflicting retries, rollback and cross-organization IDs |
| Worker lease | 3 → 3 | 3 → 2 | Reused worker identities, exact expiry and exhausted retries |
| Publication | 3 → 3 | 3 → 3 | Changed ownership, lost authority and ambiguous replies |
| Replication | 3 → 2 | 1 → 1 | Reordering, withdrawal and atomic conflict handling |
| Billing | 3 → 2 | 0 → 2 | Corrections, interval union and exact arithmetic |

## What broke on assembly

All three earlier-version builds passed every independent and writer suite. One of three revised builds did. Each failure below comes from a different submitted file.

- In round one, `r24` caught all three billing faults but omitted identifier validation. A blank ID could lead to a conflict or rate error instead of invalid input. The smoke and end-to-end journey still passed. Both generated billing gates caught it.
- In round three, `r65` read a field on a null row before checking the row type. The resulting attribute error violated the expected validation error. Both generated replication gates caught it on its own.
- In that same round, `r56` used a helper provided by the starting access module. The parallel access repair `r61` replaced it. Both passed in isolation with full fault detection. Together the service could not import. All 12 generated checks blocked that build. After restoring only the missing validation primitive locally, both replication gates still blocked the malformed row. An ordinary import smoke test on the combined build would have surfaced the dependency cheaply.

The billing ticket says identifiers are valid and the replication ticket describes an iterable of dictionaries. Either can read as an input guarantee. The graders treated the explicit invalid-row clauses as including these inputs. Keep those frozen scores and clarify input boundaries for the next study. Even setting both disputed cases aside, the third revised build still cannot start. The [mixed-owner replay](mixes.csv) had 81/81 passing combinations before and 54/81 after. All 27 errors share the same reservation repair. This is one dependency failure with multiple reproductions.

## Cost and speed

| Writer measurement | Earlier version | Revised |
| --- | ---: | ---: |
| Total relative token units | 8,134,515 | 8,245,898 |
| Median relative units | 329,102 | 332,975 |
| Highest relative units | 456,131 | 509,343 |
| Sum of session times | 887.1 s | 907.1 s |
| Median session | 35.1 s | 35.6 s |
| Slowest session | 50.0 s | 50.4 s |
| Sessions over 45 s | 3 | 7 |

Twelve pairs cost less and nine finished faster. Dividing **all writer spend by accepted repairs**, including the two failed attempts in spend, gives +10.58% overall and +10.12% on the backlog. Time per accepted repair rose 11.55% and 15.25% respectively. These exclude the cost of discovering and fixing integration issues. Dividing by full successes instead gives −36.64% in spend overall. That ratio rewards stronger regression tests but cannot offset a broken build.

The three backlog rounds moved spend by +7.25%, −1.93% and −10.86%, and time by +11.27%, +2.97% and −6.09%. The repeated small tasks exceeded the 10% spend threshold. Excluding stock changes the overall spend delta to −1.62%. A single revised stock run had 14,346 uncached input tokens. No cause can be isolated. The direction of the cost difference is unstable.

Use the [earlier relative weights](../RESULTS.md#measurement-and-limits) of 20 per uncached input token, 1 per cached input token and 100 per output token. The CLI provided cumulative completed-turn counters. Giving cached tokens weight 2 instead shifts the overall change to −0.71%. The earlier 33 used native sessions with active turn timings. These 66 used CLI process timings. Compare arms within each experiment. Repeated cases are correlated. This measures neither Claude billing nor a long-running team's elapsed time. Parent coordination, local grading, human review and rework are outside the writer comparison.

## What a reusable gate buys

- Setup passed on the control and restoration 18/18 times. **15/18** gates caught all three faults, compared with 7/9 in the earlier sample. On the original cases alone it was 4/6. The linked cases scored 11/12. Total detections were 50/54, compared with 24/27 previously. Median setup took 63.0 s with a 76.4 s maximum. Its median weighted cost was 85% above a revised writer. Clean local replays took a median 0.187 s across 36 executions.
- In [96 pairings](paired_gates.csv), both gates rejected each of the two bad individual repairs. Six other rejections came from three otherwise passing replications paired with two gates. Both gates assumed an update would attempt an insert. A direct update legitimately skipped that trigger. On disposable copies we targeted a new key for insert failure and an existing key for update failure. Both gates then accepted all five valid replication repairs and still rejected the malformed one. Neither lost a previously detected seeded fault.
- Only **11/18** drivers discovered a new failing test file, including **5/12** for the backlog. The rest selected named suites. A targeted gate can be correct for its declared checks while leaving new tests out. All 42 pairings with those seven gates had unchanged observed counts. Confirm discovery once or explicitly run the separate writer suite.
- [Whole-build replays](build_gates.csv) ran each of the 12 installed backlog checks on every assembly without writer test files. Rows with `patched=1` isolate the import repair on round three. Separately, repairing all three implementation mistakes and both trigger assumptions on disposable copies cleared all six builds, 14 suites and 12 gates each. This diagnosis used known failures and earns no credit in the comparison.

**Next experiment.** Before parallel handoff, flag any new dependency on a sibling's unpublished helper. Run one cheap import or startup check immediately after assembly. Run the existing risk checks and confirm that new regressions actually execute. When a check rejects an alternative implementation, validate the fixture against the contract before asking for another rewrite. Retest on unseen tasks before promotion. This study changes no runtime behavior and adds no automatic agent calls.

## How to repeat it

Use the [study environment](../README.md) and two clean copies of Forge at `cd5d597` and `9e14d43`. Use the new study driver with each pinned kit. Both arms use Forge. The changes include guidance on testing individual fields and aggregation, plus bootstrap guidance on checking that a fault changes the final result.

1. Freeze the [tickets](tickets), [shared plan](app/PLAN.md), [independent checks](checks), [controls and faults](lab.py), prompts, limits and [trial order](trials.csv) before dispatch. Each session gets a fresh directory. Keep the other arm, grader, fault list and results outside it. For writers, supply a single broken owner and working neighbors. For setup, supply a working implementation and the contract. Calibrate the smoke and external checks first. No feedback or retries between attempts.
2. Run two paired rounds on stock, tariff and digest. Run three paired rounds on access, submit, lease, dispatch, mirror and charge. Alternate arm order across cases and repeats, reverse case order in even rounds. Add two separate candidate-only setup sessions per case. Keep setup out of the arm comparison.
3. Use one GPT-6.2 Sol medium session per row, at most three at once. We used ephemeral Codex CLI 0.180.0-alpha.5.1 in workspace-write mode. We disabled user config, memory reads, delegation, web and optional integrations. Model and effort were requested on the command line. Wall time includes process startup through exit. The per-session deadline was 210 seconds. Stop dispatch on an infrastructure or access failure. Count failures and retain their usage. A new material miss blocks rollout. Review cost or time increases above 10%.
4. Check commands and changed files before executing submitted code. Use trusted disposable environments. Working directories and Python isolated imports alone cannot prevent all cross-directory reads. Compare the approved edits, host completion, visible instructions and usage. Recreate the install and check its starting file hashes. No model is needed for the following commands.

From `evals/study` use a fresh destination per command. The grade command requires a reviewed result in the writer directory.

```sh
python3 -B -m unittest test_backlog
python3 -B study.py prepare lease /tmp/writer --kit /path/to/kit --host codex
python3 -B study.py prepare lease /tmp/setup --kit /path/to/kit --host codex --setup
python3 -B study.py grade lease /tmp/writer --execute
python3 -B ratios.py
```

Use the [prior prompts](../READINESS.md) with the same substitutions. For the six new writers replace the editable file list with the one ticket module and new `test_change.py`. For example, use `lease.py and new test_change.py`. No other production edits are allowed. The following checks run after collection.

- **Accepted repair** requires scope, host completion, public and independent checks and a regression that fails on the starter and passes on delivery. **Full** additionally requires the new suite to pass on a different correct implementation and reject each of three single faults. Fault counts are diagnostic and can include a rejected repair. These are repeated opportunities on 27 distinct faults.
- **Assembly** uses `backlog.lab.integrated({case: directory, ...})` with six paths from one arm and round. Keep the six production files together and run each writer suite separately against that same build. The journey covers lost replies, revocation, retries, persistence, tombstones and withdrawals.
- **Generated gates** use the [prior procedure](../READINESS.md#can-an-agent-create-the-checks-on-an-existing-project) with `lab.control()` and `lab.variants(case)` for new cases. Verify the clean installation, each single fault and restoration. Inspect failure causes. Require strict current status on clean passes. Never run untrusted reporters on a live system.
- **Additional diagnostics** pair each submitted repair with both unmodified gates for its case. Copy the writer tests alongside each gate, leaving discovery to its driver. Replay submission, control, the three faults and restoration. Compare test counts on the control. A separate overlap test mixes submissions from four owners within each arm. These checks were added during the study and do not alter the frozen scores.

The [trial log](trials.csv) contains per-session measurements. Times are seconds. Exposure indicates that the assigned guide text appeared in tool results. The grade and gate timing columns are local replays outside the agent timer. The [assembly log](integrated.csv) and [paired gate log](paired_gates.csv) use the same session order and IDs. The kit contains sanitized measurements and synthetic data. Exact agent outputs and host transcripts stay outside the kit. The ratios command recomputes paired metrics from observations. New model calls can produce different submissions.

For the [discovery probe](discovery.csv), add a temporary `test_change.py` containing a single deliberately failing unittest named `test_unique_probe` to each clean setup in isolation. Check the failure message. Replace it with a passing assertion and confirm that the observed case count increases by one from the initial clean gate. A narrow driver can legitimately select a smaller suite. Its green result leaves future tests unverified unless another required command runs them.

For the [overlap replay](mixes.csv), form the Cartesian product of the three submissions for each of access, submit, lease and dispatch, keeping the same arm throughout. Overlay their four production modules on `lab.control()` and call `lab.hidden("overlap", files)`. A reply arrives after expiry, the same worker reacquires the job and another organization reuses its local key. Check both receivers, final reservations and worker generations. The control passes. Substituting either the original reservation or lease starter makes this test fail.
