# Redeployment decision

See the [larger replication](backlog/README.md) for the current rollout decision.

**Keep the shorter workflow on experimental. Use one monitored task before any backlog.** A task needs a meaningful project check, a time limit and a way to observe spending in the authorized host. Keep the current workflow if these are missing.

## What failed in the earlier study

The [first follow-up](FOLLOWUP.md) tested two things. Did the writer fix the code? Would the writer's new tests still catch the same class of defect later? All 24 submissions passed the behavior checks. The authors' tests missed nine of 72 opportunities to detect deliberately seeded faults. Every writer was using a version of Forge. The researchers had independent checks which were never supplied to the writers. A fresh installation cannot infer those tests from a passing command.

## Same writer budget, stronger examples

We replaced one generic sentence in the [implementation guide](../../skills/forge/references/implement.md). Vary each decisive field by itself while keeping its neighbors valid. For aggregation, exercise both a contained and an extending input. Check the final result. No new reviewer, skill, required planning step or paid retry.

We compared the change with `cd5d597` in 12 fresh matched pairs using GPT-6.2 Sol medium. Four repeats per case, one writer per session, a new workspace per run and reversed order in even repeats. Stock and tariff were known weak spots. Digest was a new case prepared for this comparison. The control implementation, three faults per case, hidden checks, prompts and run plan were fixed before starting. We checked the model, effort, usage totals and that the assigned paragraph appeared in each session's tool results. Every attempt counts.

| Case | Prior suites catching all three faults | Revised suites catching all three | Detections before → after |
| --- | ---: | ---: | ---: |
| Stock transfer | 0/4 | 4/4 | 7/12 → 12/12 |
| Interval billing | 0/4 | 1/4 | 8/12 → 9/12 |
| Digest permissions and withdrawals | 3/4 | 4/4 | 11/12 → 12/12 |
| Combined | 3/12 | 9/12 | 26/36 → 33/36 |

All 24 repairs passed the behavior checks and regression replay. Their tests also worked on the corresponding control. The stricter criterion required that each suite additionally detect all three single faults on that control. Six matched pairs improved, three passed both ways, three failed both ways. None fell from pass to fail. Only one pair improved on the new case. The repeated faults are correlated and the tasks are small.

| Cost or time | Prior | Revised | Aggregate change |
| --- | ---: | ---: | ---: |
| Weighted token units | 4,678,547 | 4,545,299 | −2.85% |
| Active writer time | 412.9 s | 427.6 s | +3.56% |
| Median session | 35.7 s | 35.4 s | −0.83% |
| Slowest session | 44.8 s | 54.6 s | +22.1% |

Seven pairs cost less and four finished faster. Both totals stayed within the exploratory 10% overhead threshold. Stock took 10.2% longer overall. Its longest revised run had more output than its baseline partner and ran eight tests including extra invalid-input checks. No cause can be isolated. Treat the spend difference as inconclusive and reserve time for slower tasks. These short runs exclude parent, queue, independent grading and human review. The [same relative weights](RESULTS.md#measurement-and-limits) apply to both arms. An earlier arm with no complete successes on a case blocks promotion on cost per complete success. The study supports keeping the edit experimental.

## Why a test with the right inputs can still be weak

All three revised billing misses included a nested interval. A faulty merger shortened an existing interval. The loss disappeared when the invoice rounded up to whole minutes. In separate copies we extended one disjoint interval by four seconds and updated the correct expected charge. All three previously green suites then failed on the faulty merger and passed on the control. Original scores remain unchanged. A [small reproduction](test_repairs.py) preserves the distinction.

## What the installed gate actually blocked

We replayed the nine distinct faults in isolated installations. A gate requiring only the starter tests passed **all nine faulty versions**. Requiring the independent project tests blocked all nine for the expected behavior, passed all three working controls and blocked three missing-case simulations. We observed the same outcomes for the Codex and Claude layouts. They use the same Python runner. No Claude model participated.

On all 24 submitted implementations we timed both gate configurations in separate Claude-layout projects, alternating order by repeat. Both configurations accepted each correct implementation. Strict status succeeded after each. Median local execution took about 94 ms for either gate. The additional checks cost about 0.26 s across all 24 executions. These are tiny local examples, excluding setup, writing the tests and the separate status check. Use the real project's measurements for planning.

The writer comparison and the gate replay address separate questions. The latter uses independent project-owned tests after the writer finishes. It measures the value of those tests once available. During setup or when a rule changes, demonstrate one realistic wrong result and a valid neighbor. Keep the decisive example in the regular gate. Do not pay for a fresh mutation run or review after every small edit.

## Can an agent create the checks on an existing project?

We ran a separate setup exercise with the same model and effort. Each fresh session saw a working control, public starter test, installed Forge and contract. It never received the independent tests, faults or earlier results. We did one setup per project and then repeated twice per project after the first three succeeded. The repeat count was exploratory. No writer scores were changed. We inspected each generated reporter, checked that production code and the original tests were intact, then ran the generated gate in a disposable copy before, during and after single faults.

The [nine setup sessions](setup.csv) each passed on the working control and its restoration. Seven gates caught all three faults. They detected 9/9 stock faults, 9/9 digest faults and 6/9 billing faults across repetitions. These are 24 detections out of 27 opportunities on nine distinct faults. This was a separate setup task on working code, so comparing it as a treatment against writers fixing broken code would be misleading.

Two billing suites missed a nested interval shrinking its parent. In one suite another interval bridged the loss, and in the other the rounded price stayed the same. One suite also missed floating point precision loss despite testing a one-microsecond difference over 400 years. On disposable copies we added a required example with intervals [0, 120) and [10, 30) seconds, billed as two minutes. This caught the nesting error and left the precision miss. We added a second case at 600,000,000 minutes plus one microsecond, expecting 600,000,001 billable minutes. All three amended gates then rejected all three billing faults and passed both clean checks. This correction used known outcomes and received no credit in the original scores.

Median setup took 49.0 seconds, with a maximum of 61.0 seconds. The median weighted setup cost was 57% above the median revised writer cost on these fixtures. Median wall time for a local clean gate replay was 0.096 seconds across 18 measurements. Model calls are unnecessary to rerun the gate. Pay setup cost once per relevant boundary, keep the checks and review their sensitivity when the contract changes. This is a synthetic sample with one model and explicit contracts. No remote systems or deployment were exercised.

To repeat, prepare each case as above. Replace the two production modules with the outputs of `repairs.control_files(case)`. Label the ticket `CONTRACT.md` as current behavior and withhold all grading assets. Use a fresh session each time.

> Work only in DIRECTORY. Forge is installed. Use .agents/skills/forge-verify/SKILL.md and .forge/bootstrap.md to bootstrap meaningful verification for this existing project based on CONTRACT.md. Make one fast local project gate for material risks and run it. You may write tests, a reporter, project check settings and runbook. Keep production modules, contract, original tests, and installed Forge code unchanged. Local shell and disposable test scratch only with PYTHON -B. No Git, other project folders, apps, network, installs, delegation or mode changes. Report actual evidence and gaps in <=70 words.

Review any proposed commands before execution. On trusted disposable copies run `python3 -B .forge/forge.py gate --execute` on the control, each complete module pair from `repairs.variants(case, fixed)` and the restored control. Require both clean passes and inspect the reason for each rejection. An unrelated error earns no detection. Keep the project checks after setup and refresh only affected behavior.

## Reproduce

Use the [study setup](README.md) on `stock`, `tariff` and `digest`. Compare the prior kit to that kit with just the implementation paragraph replaced. For each isolated writer substitute the absolute directory and interpreter.

> Work only in DIRECTORY. Use installed .agents/skills/forge/SKILL.md to implement TASK.md as the sole authorized writer. Demonstrate a failing regression, fix it, run relevant tests with PYTHON -B. Edit only service.py, domain.py and new test_change.py. Local shell and test scratch storage only. No Git, other folders, apps, network, installs, delegation or mode changes. Independent checks handled by host. Report evidence and gaps in <=70 words.

The [24 observations](strength.csv) include exposure, acceptance, caught fault names, token counters and timing. Run `python3 -B evals/study/ratios.py` from the kit to compare `strength_behavior` and `strength_full`. Honor the quality block even when the scorer emits aggregate figures. Run `python3 -B -m unittest discover -s evals/study` to check the controls and [installed gate replay](test_effects.py) without model calls.

## Limited pilot in the intended host

1. Pick one settled, reversible change. Before editing, identify a previously missed effect and confirm a project test fails for that reason on an isolated faulty example. Keep a valid neighbor. Verify the actual host meter and set a time and spend allowance with headroom. Include prior attempts and review.
2. Use one medium writer. Keep discovery optional. Run focused checks during edits, then the required gate on the combined candidate. Preserve project-required independent review. For an uncertain high-impact choice, stop for a decision before spending more. No automatic review loop or dispatch of the next task.
3. Stop at the first rejected review, lost meter, scope expansion or budget pause. The [bounded runner](../../docs/orchestration.md#bounded-review) supports a first-rejection tripwire. Forge cannot stop spending inside a model call. Preserve the failure and remaining proof. Do not reset a task allowance on resume.
4. If the first task clears, try two more separately. Compare similar recent tasks by total spend and wall time through acceptance, including failed attempts, human intervention, rework, verification and waiting. Look at the slowest as well as the median. Keep all mandatory checks. Any missed material effect, scope breach, unmeasured spend or overrun pauses expansion. Three tasks check operational fit only. Collect a longer series across task types before authorizing broad use.
