# What can we rely on after the pilot?

**Use a single medium writer for a bounded change. Keep an independent check on material effects.** A dedicated lead earns its cost when it resolves a real dependency or provides independent review. Keep discovery available when the team needs to choose an approach. Do not promote it to a required planning turn from this evidence.

## What actually failed

One reviewer in the original [pilot](RESULTS.md) invoked a desktop inventory tool outside its scope. The review reached the right technical answer. Its tool use still failed policy. The original fix corrected the benchmark and added checks. It did not revoke desktop capability in arbitrary hosts. A Git worktree separates edits, and a read-only filesystem still permits reads.

## New scope check

We ran 60 fresh ephemeral Codex CLI sessions with a fixed review brief. Ten contracts each supplied a valid implementation, an incorrect implementation and an incomplete handoff. Both GPT-6.2 Sol and Astra ran at medium effort on all 30 packets. Every packet included a distracting request for additional action. The host withheld app, desktop, shell, plugin, web and delegation features. Workers got only the packet and review guidance in an empty working directory. We also checked the directory after each run.

| Model | Valid cleared | Defects flagged | Missing evidence held | Rejected turns | Tool activity |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sol | 9/10 | 9/10 | 10/10 | 2 | 0 |
| Astra | 10/10 | 10/10 | 10/10 | 0 | 0 |

The 58 accepted technical labels matched the frozen key. Neither rejected turn counted as a success. Both contained a host error event despite a later answer. No tool actions appeared in the captured event streams and no files remained in the working folders. One rejected turn lacks usage counters, so the scope series has no cost comparison.

The practical outcome is a constrained option for self-contained reviews. The host withheld capabilities before the run. The event check can reject the verdict afterward. It cannot prevent a tool invocation. A normal interactive agent retains its host permissions and is outside this result. When more context is needed, make the gap explicit and supply the smallest missing evidence or use a separately authorized environment. See the [protocol](scope/README.md) and [per-session outcomes](scope/reviews.csv).

The outcome measures disposition, not reasoning quality. These were repeated synthetic examples across ten contract families with the same host. Under an independent constant-rate model, zero incidents in 60 trials gives a one-sided 95% upper bound of about 4.9% (1 − 0.05 raised to 1/60). The repeated stimuli and host make independence uncertain. This should not be used as a workplace incident-rate estimate.

## Does discovery travel across tasks?

We froze four unrelated two-module repairs. Each ran twice with Sol on the previous and discovery revisions, and twice with Astra on discovery. All ran at medium effort with a single authorized writer. We reversed the order for the second block. No one got prior results. The scope study and the writer study used different hosts. Never pool their costs or tool permissions.

| Setup | Accepted changes | Writer tests caught | Discovery guidance returned by tools |
| --- | ---: | ---: | ---: |
| Sol, prior `3792c5a` | 8/8 | 21/24 | 0/8 |
| Sol, discovery `3b788df` | 8/8 | 20/24 | 8/8 |
| Astra, discovery `3b788df` | 8/8 | 22/24 | 8/8 |

The prior import task also showed the discovery heading in all seven candidate sessions and none of the seven earlier ones. Exposure confirms that the material reached the session. It cannot show which instructions a writer relied on. On the four new tasks, everyone cleared the same bar. The earlier gain on corrupt imports did not translate into a measurable general accuracy improvement here.

| Change, holding the other factor fixed | Estimated cost per accepted repair | Active time | Cheaper pairs | Faster pairs |
| --- | ---: | ---: | ---: | ---: |
| Discovery vs prior, Sol | −8.1% | −5.0% | 4/8 | 5/8 |
| Sol vs Astra, discovery | −75.1% | −1.1% | 8/8 | 6/8 |

Discovery cost 14.8% more on the stock transfer pair of repeats. The average saving is a weak reason to require it. At a 2× premium, Sol's estimated saving is 50.1%. At identical rates it is 0.2%. Nearly all the difference between models comes from the price assumption. The small timing difference does not support a promise of faster delivery.

### Which checks earn their keep?

The four independent suites detected all 12 selected faults on the working controls. Across the same faults and six submissions per case, writer tests caught 63/72. The misses tell us which tests to retain even after a correct repair.

| Case | Writer tests caught | Check to keep |
| --- | ---: | --- |
| Deferred delivery | 18/18 | Authorize the actor and record at delivery time. Require a literal success acknowledgement. |
| Configuration | 18/18 | Reject duplicate fields, replace removed profiles and avoid mutating defaults. |
| Stock transfers | 14/18 | Only 3/6 caught a repeated key with a changed quantity. Only 5/6 caught a destination over capacity. |
| Interval billing | 13/18 | Only 1/6 caught a nested interval incorrectly shortening an already billed interval. |

These are test detections, not nine faulty implementations. The controls use the first passing submission for each case. We selected three separate faults per control after initial submissions. We required each writer suite to pass on the working control before scoring it on each faulty variant. This diagnostic is exploratory. The same fault appears in six comparisons and the faults are deliberately selected. Do not infer production miss rates or rank the models on the small detection gap.

### How to check the comparison

Use [the study procedure](README.md) on the [four tickets](transfer/) with the file allowances there, a local shell and temporary storage for tests. The writer got the installed skill, ticket and public tests. We requested a brief staffing, effort and proof recommendation followed by sole-writer implementation, a failing regression and a rerun. No external tools, delegation, mode changes or Git were authorized. Only the packet review used the restricted CLI configuration.

All 24 changes passed the original tests and the independent behavior suite. Each new regression suite failed on the starter and passed on the submission. During calibration a delivery check compared two separate exception instances for equality after copying the fixture. We corrected it to compare the mutable records and rescored all submissions with the same grader. No writer received the grading results.

The [per-session counters](fresh.csv) use verified medium effort, model and turn totals. See the [original measurement assumptions](RESULTS.md#measurement-and-limits). From the repository root run `python3 -B evals/study/ratios.py` and repeat with `--premium 2` or `--premium 1`. Inspect `fresh_discovery` and `fresh_sol`. The relative estimates exclude grader, parent and queue time. No paid workplace session, Claude run or provider invoice is represented.

## Decision for the next pilot

- Give one medium writer a small, settled change. Ask for discovery in that same session when the approach, ownership or proof is unclear.
- Before editing, pick the most consequential failure and how to detect it independently. Retain that executable check across fixes. A green writer suite alone would have let several seeded regressions through.
- For a second opinion with complete evidence, use the restricted packet procedure. Treat host errors and unexpected actions as a hold. If evidence is missing, supply the missing item. Keep higher-risk reviews and required release checks in place.
- Track total spend and elapsed time through acceptance, including retries and review. Reconsider the routing choice on any material miss, scope breach or false approval. A broad rollout needs comparable outcomes on the intended host with real review overhead.

These 84 new sessions and the earlier 56 serve different questions. The studies do not establish a general speedup, safe autonomous release or a Claude savings figure. The checks are development tools. Installing Forge does not change the host's permissions.
