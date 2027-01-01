# Cost and quality pilot

## Deployment decision

Keep discovery on request, in the current session. Try an economical medium writer for a settled change. Preserve independent verification on consequential boundaries. Route unresolved high-impact decisions to stronger reasoning. This pilot provides no basis for buying extra effort for every implementation or for removing a verification step.

## Matched repairs

We ran 28 fresh GPT-6.2 writer sessions. In the main comparison each model received each of two repairs twice on both the published experimental revision `3792c5a` and discovery candidate `3b788df`. The second block reversed the first block's order. Four more sessions tested extra-high reasoning with Astra on the discovery candidate. A separate eight-session follow-up changed one paragraph. No session received the hidden results before finishing.

| Change | Matched pairs | Relative cost | Elapsed per attempt | Lower cost pairs |
| --- | ---: | ---: | ---: | ---: |
| Discovery vs prior, medium | 8 | −2.6% | −1.2% | 5/8 |
| Sol vs Astra, medium, both revisions | 8 | −73.8% | +0.5% | 8/8 |
| Astra extra-high vs medium, discovery | 4 | +40.4% | +48.5% | 0/4 |
| Additional example vs discovery, medium | 8 | −5.7% | +1.9% | 5/8 |

All 28 changes passed their original checks, the corrected independent suite and the regression replay. Every set of writer tests passed on the alternative reference. They caught all four booking faults in 14/14 runs. Relay tests caught revocation, overwritten content and a skipped peer in 14/14, but only 1/14 caught insertion order replacing sorted delivery. The original medium suites caught 56/64 seeded faults. Extra-high caught 14/16. The follow-up caught 29/32.

The extra wording asked for examples where the wrong implementation fails, suggesting different creation order or overlapping keys. Only one of four repeat relay runs caught the ordering defect with the hint, versus zero of four on discovery alone. We discarded the hint. Keep the ordering check in the project suite. All three conditions had perfect implementation scores here, so the tasks are too easy to rank general coding ability.

Rerun `python3 -B ratios.py` on [the writer observations](writers.csv). For pricing sensitivity use `--premium 2` or `--premium 1`. At twice the cost per token instead of four times, the Sol writer estimate falls from 73.8% savings to 47.6%. Sol was quicker in only three of eight pairs. No evidence here supports a writer speed claim.

## Fixed handoff for orchestration leads

The host first requested a staffing decision, then delivered one of two frozen packets. Each had one working change and one green but defective change. In A a changed-quantity retry was accepted. In B a withdrawn reader still got a bulletin. Each version and model saw both packets once. Phase two in B explicitly limited tools to the shell after an out-of-scope observation in A. We used separate sessions and directories with the same host permissions. The lead operated on the submissions. No repair agent was actually dispatched in this replay.

All eight prioritized the ledger, preserved four verification credits and deferred the open-ended detector, proof and label work. All eight found the right defect, held the affected change and provisionally accepted its healthy neighbor. Each recommended seeking approval for one economical writer. There was no improvement to the decision from discovery on this brief. Across four matched pairs, discovery used 0.1% less estimated spend and 30.1% more elapsed agent time including review. The staffing turn alone took 19.6% more elapsed time in aggregate. The times are short and host load was uncontrolled.

**Scope failed once.** The Sol lead on candidate packet A reported reading the desktop inventory outside the assignment. The tool record confirms an extra tool invocation. The lead reported opening no applications. Count the technical answer separately. On a strict scope criterion the candidate lead arm passed 3/4 versus 4/4 previously. One event cannot establish a model effect. Use an environment that only exposes required tools and project files. A prompt cannot enforce that restriction.

**Calibration correction.** We excluded the first three lead attempts. A Sol lead correctly demonstrated that a generator expression converted a callback's StopIteration into RuntimeError. All three also noticed missing regression files. We reproduced the exception, added a check, fixed the reference, supplied real regressions in both packets and restarted both arms. Rechecking all 28 writer submissions changed no scores. This is a discovered defect in the benchmark itself, outside the planned comparisons.

## Real maintenance task

The [comparison tool](compare.py) was itself developed with Forge. The first implementation could hide a newly failing repeat behind a compensating win, and could silently omit a whole pair. We gave the same [change request](comparison-task.md) to two Sol leads and two Astra leads, each with one fresh Sol writer, then two solo Sol writers. All used medium effort and the discovery candidate. Leads dispatched via the host and reviewed their writer's actual result. Each team got one writer and no repair round. Solo sessions self-reviewed. Five separate checks covered the loss, preserved acceptance, invalid plans, opaque labels and CLI behavior. They failed on the old tool and passed for all six submissions. We integrated the second team's solution with small CLI and test refinements and exercised all 64 three-pair pass/fail combinations.

| Two trials per setup | Cost vs Astra lead + Sol writer | Time vs same baseline | Technical checks |
| --- | ---: | ---: | ---: |
| Astra lead + Sol writer | baseline | baseline | 2/2 |
| Sol lead + Sol writer | −61.7% | −4.6% | 2/2 |
| Solo Sol | −80.9% | −40.2% | 2/2 |

Against the all-Sol team the solo writer saved 50.0% and 37.3% of active time. A Sol lead instead of an Astra lead saved 37.7% under a 2× price ratio. Neither result tells us how a Claude model would behave. Solo assignments ran last, caching can vary and this ticket required no production permission or architecture decision.

Technical acceptance alone misses process issues. Three leads ran tests that created temporary files despite a no-writes instruction. No persistent project edits by those leads were observed. For read-only reviews isolate scratch space explicitly and use a read-only project mount. A writer incorrectly flagged a preexisting JSON setting as a concurrent edit. The unchanged starter contained it. A solo test used a platform-specific file descriptor. These issues are reasons to inspect the patch before integrating.

## Harder multi-file holdout

We added the [offline import ticket](batch/TASK.md) after the first repairs hit a ceiling. It starts from the existing rewards example, changes the ledger and CLI, and requires coordination across retries, consistency, diagnostics and concurrency. We fixed the first eight trials at two repeats per model and version. All eight passed the original suite and the newly written hidden checks.

After inspecting early attempts we added three exploratory cases, then rescored every submission. The command must reject excessively nested data. An import must preserve a missing or corrupt balance for diagnosis. A stored text balance of `4credits` can become a number during SQLite addition. A check at commit can then miss the original corruption. Detect the inconsistency inside the same transaction before applying updates and check again before commit.

| Initial repeats | Earlier Forge | Discovery |
| --- | ---: | ---: |
| Sol medium | 0/2 | 2/2 |
| Astra medium | 2/2 | 2/2 |

In the first eight trials both earlier Sol submissions accepted the corrupt balance. Sol cost 80.0% less per attempt and took 24.7% less time. Including failed attempts it took 50.6% **more** time per accepted change. The scorer blocks model promotion for those losses. It also blocks relative savings claims when an arm has zero accepted changes for a case. All six passing submissions checked the balance before as well as after the update. The two misses checked it only afterward.

### Fresh repeats after freezing the stronger checks

On the three additional Sol pairs the prior version passed 1/3 and discovery passed 2/3. One pair improved, one passed in both versions and one failed in both. All six passed the original hidden suite. Discovery used 11.8% less per attempt and took 4.7% less time in this follow-up. Across all five attempts per version the split was 1/5 vs 4/5. The first two pairs helped identify the challenge, so only the last three are fresh evidence on that test. This remains one ticket.

The strongest actionable result is more specific. Across all 14 attempts, every submission that accepted the corrupt balance passed its own tests. Preserve a check at the storage boundary with the malformed starting value. Discovery may help select the right work, but it cannot enforce that invariant. Keep the high-impact check regardless of writer model. Do not assume that an agent's stated effort or role reflects what ran. The measured writer effort here was medium.

## Measurement and limits

The 56 scored trials comprised 28 repairs, 8 fixed lead reviews, 6 maintenance changes and 14 multi-file imports. Inputs are [writer counters](writers.csv), [coordination counters](coordination.csv) and [batch counters](batch.csv). We checked assigned model and effort against host records. We used cumulative usage and measured turn durations, including both lead turns and the writer on a team. Each total matched the corresponding per-call usage. The pilot used short contexts, with no separately reported cache write units. Time sums active turns for sequential stages, excluding host scheduling and manual handoff delays. Research, building fixtures, running the external grader and overhead of the parent study are outside the comparison. No company checkout or provider invoice was used.

Cost is a relative API estimate. Use 20 units per fresh input token, 1 per cached input token and 100 per output token including reasoning. Apply the premium multiplier to those weights. This matches the short-context ratios for [Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol) and [Astra](https://developers.openai.com/api/docs/models/gpt-6.2-astra) at measurement. The 2× alternative illustrates the [Sonnet and Opus price gap](https://platform.claude.com/docs/en/about-claude/pricing) for the same token mix. It does not simulate Claude's token counts, cache behavior, billing or quality. Check live rates when repeating.

Changes compare aggregate totals over equal numbers of attempts. For example, every lead finding was technically correct, but counting the scope violation raised discovery's cost per accepted lead outcome by 33.2%. The scorer flags this as blocked. Keep discovery available by request and do not make it automatic. There is no demonstrated reason here to escalate every review or to promote the candidate on savings alone.

Next, test on unrelated multi-file tasks with ambiguous boundaries and realistically expensive verification. Pair the actual authorized host and model levels, preserve failed spend, compare independent detection of high-impact faults and measure wall time through the final gate. Separate repeated attempts on familiar fixtures from evidence of generalization.
