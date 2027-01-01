# Three versions of Forge in 96 fresh sessions

**Hold promotion.** Keep the hybrid on experimental for its protection against repeated verification. We did not find a meaningful reduction in total cost. All three versions delivered the same number of behaviorally correct repairs. The hybrid saved about a second per repair against the original version, and that saving disappeared once setup was included.

## Quality

All 96 sessions finished without retries or exclusions. All saw their assigned guide in command output and stayed in the observed edit scope. We tested eight tasks with three repeats per version plus separate project check setup. Four tickets were unseen when the hybrid was frozen. This comparison uses fresh results for all three versions. Do not pool them with the [prior 96](../replication/README.md).

| Repair measurement | Old | Updated | Hybrid |
| --- | ---: | ---: | ---: |
| Behavior and regression pass | 21/24 | 21/24 | 21/24 |
| Also accepts a valid alternative and detects all three planted defects | 9/24 | 10/24 | 8/24 |
| Planted defects detected by writer suites | 56/72 | 58/72 | 56/72 |
| Additional diagnostic fault detected | 22/24 | 17/24 | 19/24 |
| New tasks passing behavior | 12/12 | 12/12 | 12/12 |
| New tasks with full credit | 5/12 | 6/12 | 6/12 |
| New tasks, planted defects detected | 26/36 | 27/36 | 28/36 |
| Complete depot assemblies passing | 3/3 | 3/3 | 3/3 |

The hybrid had three full-credit wins, four losses and 17 ties against old. Against updated it had two wins, four losses and 18 ties. Its full successes by round were 4, 2 and 2 versus 2, 4 and 3 for old and 4, 4 and 2 for updated. Both the baseline and hybrid used the exact same writer reference. A one- or two-repair difference here cannot establish a reliable writer advantage.

**All nine parser submissions failed** the strengthened invalid-prefix checks. All nine writers' suites caught the original three planted defects. Each corresponding project gate rejected all nine actual defects. This is evidence for retaining independent, runnable project checks. It also shows why mutation sensitivity alone is inadequate. On the new work all 36 depot submissions and nine assemblies passed the additional model comparisons. No reservation writer covered all three seeded faults. All three independently created reservation gates did.

## Cost and speed

| Measurement | Old | Updated | Hybrid |
| --- | ---: | ---: | ---: |
| Total writer units | 7,514,770 | 7,506,420 | 7,416,161 |
| Mean writer seconds | 35.60 | 34.96 | 34.43 |
| Median writer seconds | 34.86 | 33.58 | 33.16 |
| Maximum writer seconds | 45.59 | 48.50 | 46.20 |
| Units including setup | 12,291,828 | 12,973,710 | 12,806,774 |
| Session seconds including setup | 1,334.98 | 1,374.82 | 1,375.14 |

| Hybrid change | Cost vs old | Time vs old | Cost vs updated | Time vs updated |
| --- | ---: | ---: | ---: | ---: |
| Per repair attempt or behavior pass | −1.31% | −3.27% | −1.20% | −1.51% |
| Per repair with full credit | +11.02% | +8.82% | +23.50% | +23.12% |
| Per new task repair attempt | −4.38% | −5.78% | −2.38% | −2.71% |
| Per verification setup | +12.84% | +14.17% | −1.40% | +2.42% |
| Whole sample, one setup per three repairs | +4.19% | +3.01% | −1.29% | +0.02% |

Against old, writer costs changed by +1.31%, +4.09% and −8.83% in the three rounds. The last round drove the apparent saving. Removing one task at a time left the hybrid's combined cost 2.72% to 6.65% higher than old. Against updated the range crossed zero (−2.52% to +0.18%). The conclusion depends on the comparison and workload.

At these means the hybrid needs roughly 19 repairs per setup to break even on token weight against old, and eight for time. At 20 repairs the modeled cost saving is just 0.08%. This extrapolation assumes unchanged work and excludes rework. Setup should be reused whenever the evidence is still applicable. For an existing project, inspect its current test discovery and coverage before generating a replacement.

## Which checks would have stopped the work?

Each gate version saw the same 72 submitted repairs with the writers' tests. All 216 comparisons passed their control and restoration checks.

| Combined gate outcome | Old | Updated | Hybrid |
| --- | ---: | ---: | ---: |
| Detected every seeded fault | 66/72 | 58/72 | 66/72 |
| Rejected incorrect submissions | 9/9 | 9/9 | 9/9 |
| Rejected submissions accepted by the independent grader | 4/63 | 4/63 | 4/63 |

The four disputed rejections per arm were the same four billing submissions. The ticket expects an iterable of rows and specifies how to reject malformed rows. All three generated setups also demanded ValueError for a missing iterable. Four implementations raised TypeError. Resolve this contract question before rewriting a conforming implementation. Among the nine replication writers, only three caught the delayed conflict described below. That accounts for the six hybrid misses. The updated gate also missed a nested billing interval in eight combinations.

**Exploratory follow-up.** In disposable copies of the hybrid setups we added the delayed-conflict test to replication and allowed either TypeError or ValueError only for the out-of-contract call `quote(None, 1)`. We kept the invalid-row assertions and the production code unchanged. The [18 affected combinations](followup.csv) accepted all 18 submissions and detected 54/54 fault exposures after these edits. They also passed both control checks. This is a diagnosis on known failures. It earns no additional credit. Never relax an agreed requirement to make a gate pass.

For a pilot, keep the current gate for routine changes, check a new risk at the owning operation, and stop for a contract decision when the checker assumes undocumented behavior. Use a stable finding and a bounded phase for consequential repairs. Reuse the evidence after an unchanged pass. Measure paid review and repair time separately before expanding. This experiment does not justify another always-on reviewer.

## Verification and repeated work

| Setup measurement | Old | Updated | Hybrid |
| --- | ---: | ---: | ---: |
| Clean and restored passes | 8/8 | 8/8 | 8/8 |
| Also detected all three seeded faults | 7/8 | 6/8 | 7/8 |
| Detected a newly added failing test and its passing replacement | 8/8 | 8/8 | 8/8 |
| Blocked a broken application import | 8/8 | 8/8 | 8/8 |
| Stopped it during startup, before the main tests | 0/8 | 7/8 | 7/8 |
| Additional diagnostic faults detected | 8/8 | 8/8 | 8/8 |
| Setup cost in weighted units | 4,777,058 | 5,467,290 | 5,390,613 |
| Mean setup time | 60.08 s | 66.98 s | 68.60 s |
| Mean local replay time on the control | 0.131 s | 0.170 s | 0.174 s |

Hybrid setup cost 12.84% more than old and took 14.17% longer, exceeding the investigation threshold. Compared with updated it cost 1.40% less and took 2.42% longer. All versions discovered new files and caught the broken import. The separate startup check caught it earlier on seven tasks. One hybrid startup loaded only the materials module. Check that the command reaches the actual system entry point. The local replay figures average the clean and restored run of each gate. They exclude any model call.

All three replication setups missed the case where two delayed messages disagree on an older version and the current database version supersedes both. On disposable copies, adding [one regression](late_batch.py) and pinning its test ID made all three reject the faulty implementation. They passed on the valid control before and after that fault. This [targeted repair](diagnostic.csv) used observed failures and earns no credit in the experiment.

### Can Forge repeat the same verification indefinitely?

A separate [offline probe](../loop_probe.py) sent ten successive requests to the installed phase runner for each combination of revision, budget setting and passing or failing candidate. We counted distinct execution IDs, checked the exit status and confirmed the candidate could not advance on failure.

| Requests to each version | Old executions | Updated executions | Hybrid executions |
| --- | ---: | ---: | ---: |
| 10 identical requests on a passing candidate without budget | 10 | 10 | 1 |
| 10 identical requests on a failing candidate without budget | 10 | 10 | 1 |
| Same two scenarios with a budget, 20 requests | 2 | 2 | 2 |

The hybrid pauses on repeats instead of invoking the driver. A fresh engineer decision is required for an intentional repeat. One repair remains available for a wave. Existing phase tests also check review rejection, budget pauses, stale evidence, spent repair limits and blocked restarts. A stable finding key in a budgeted run links restarts within the checkout.

These pauses are guardrails on **coordinated operations**. They cannot verify that a person supplied a decision ID, stop a standalone agent repeatedly calling a test command, enforce an external billing cap or prevent all fresh sessions from restarting the same investigation. The agent experiments include no paid orchestrators or independent reviewers. The scripted request count measures redundant local executions prevented. It does not imply an equivalent percentage reduction in model spend.


## What changed

| Arm | Revision | Routine writer | Project checks | Repeat protection |
| --- | --- | --- | --- | --- |
| Old | `5f3fa7a` | Earlier guidance | Earlier setup | Budgeted phases |
| Updated | `4cf1846` | Added dependency, startup and case guidance | Calibrated setup | Budgeted phases |
| Hybrid | `710997d` | Earlier guidance, byte for byte | Same calibrated setup | All coordinated phases |

The hybrid keeps the startup requirement for parallel changes, regression IDs at collection and invalidation on reported dependencies between concurrent owners. Only concurrent packets get the extra handoff instruction. The hybrid and old writers see the same implementation reference. The hybrid and updated setup agents see the same verification skill and bootstrap guide. Differences between runs with identical guidance help gauge variability. A single favorable result cannot identify a causal effect of the change.

## How we tested

We froze all three runtime revisions first. The [study fixtures](../depot) at `a8c2cf2` include four new linked tickets and their independent checks. The familiar group used stock transfers, time billing, replication and the corrected stream parser from the [last experiment](../replication/README.md#reference-parser-correction). All arms received the same task files. Recreating the 96 starting directories gave identical file digests to their respective starting snapshots.

Each arm received three writer sessions and one project verification setup per ticket. We varied the version going first by case and repetition. The blocks were writer, setup, writer, writer. The setup sessions received the working alternative and the contract. Writers received a broken owner and working neighbors. Nobody received the independent checks, prior outcomes or a repair hint from the grader.

- Requested GPT-6.2 Sol at medium effort in fresh ephemeral Codex CLI sessions, up to three concurrently, 210 seconds per attempt. Used workspace-write with user config ignored, memory reads disabled, no subagents, no web, no apps or plugins. Each session had its own directory. We checked changed paths, command records and whether the assigned guidance appeared in command output. This cannot prove reasoning, compliance or isolation against malicious code.
- A **behavior pass** needs a successful host completion, observed edit scope, public and independent checks, and a new regression that fails on the starter and passes on the submission. **Full credit** additionally requires the writer tests to accept an alternative implementation and detect all three isolated faults. An unscorable suite earns no full credit. A setup needs current passing evidence on both the working control and its restoration. Full setup credit also requires all three detections.
- We assembled the four new modules for each arm and repeat. Every submitted writer suite ran against that assembly, together with the public checks, user journey and independent ticket checks. As a supplemental check we compared each owner and each assembly against [four independent models](../depot/oracle.py), with 120 deterministic examples or state transitions per model. Assemblies reuse the individual programs. They are not extra independent trials.
- After dispatch we added [eight additional faults](challenges.py) as diagnostics, one per task. We checked that the public smoke tests pass and the independent checks fail on those variants. They do not affect the original scores. Separately we added a failing regression file, checked a passing replacement and broke the assembled entry point. We combined each of the 72 repairs and its tests with each of its three generated project gates for 216 offline comparisons. A valid comparison needs both the control and its restoration to pass. A gate can disagree with the grader because one side tests an unsupported assumption. Inspect the reason before paying for a repair.
- Prices are relative. As in the [original study](../RESULTS.md#measurement-and-limits), one uncached input token has weight 20, cached input 1 and output 100. Use cumulative final CLI counters and elapsed launch-to-exit seconds, including unsuccessful attempts. For each group use the ratio of totals and include failed work in the numerator for cost per success. Summed durations measure session time. They omit offline grading, project setup by a human, coordinator and reviewer sessions, waiting for approval and follow-up work. No paid Claude, cloud or production workload was measured.
- Hold promotion on a new material miss or unreliable evidence and investigate overhead above 10%. This is descriptive. The 96 sessions cover eight distinct tasks and just one setup per task and arm. Results on this synthetic Python workload cannot establish an expected production defect rate. Rotate new workloads for the next comparison.

## Reproduction

From `evals/study`, use the [study environment](../README.md) and run the following offline commands.

```sh
python3 -B three_way.py
python3 -B -m unittest discover -p 'test_three_way.py'
python3 -B loop_probe.py --kit ../..
```

The last command executes the trusted kit's real coordinator in disposable Git worktrees. Use a separate checkout for each revision. There are no model calls. For new paid trials use `three_way.schedule()`, [the earlier CLI preparation commands](../replication/README.md#reproduction-and-scope) and [the writer and setup prompts](../READINESS.md#reproduce) with the correct kit, case and single-owner file where applicable. `study.py prepare` accepts `reserve`, `materials`, `windows` and `feed`. Keep controls outside the agent checkout. Review submitted commands, tests and scope before grading in an isolated copy. The CSV records support offline recalculation. Regenerating model submissions requires fresh sessions.

[Per-session measurements](trials.csv) · [Assembly results](builds.csv) · [Discovery and startup](probes.csv) · [Cross-checks](cross.csv) · [Additional faults](extra.csv) · [Repeat requests](loops.csv)
