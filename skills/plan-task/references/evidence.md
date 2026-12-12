# Choose the smallest check that could disprove the claim

Use the row that matches the risk. Retain mandatory project checks. Each technique costs time and maintenance.

| Failure | Useful intervention | What to inspect |
| --- | --- | --- |
| Callers keep creating an invalid state | Give a module one public operation. Encode alternatives with types. Validate external input at entry. Use refinements where supported. | Rejected bad input and a valid neighbor. Check the owner of the invariant. |
| Legacy examples keep spreading | Verify consumers including reflection, configuration and external APIs. Use a syntax-aware codemod for repeated edits. Retire obsolete paths within scope. | Preview diff, repeat for idempotence and check downstream behavior. |
| Imports cross a boundary | Type checker, formatter, dependency graph or targeted lint. Detect unused exports. | A forbidden edge fails and a permitted edge passes. Prevent new debt while tracking old exceptions. |
| Integration breaks | Exercise the real caller or persistence boundary. Keep a small end-to-end journey. Use focused unit tests for logic. | Action plus durable effect. Contract tests check producer and consumer assumptions. A reviewed golden file protects stable output. |
| Unusual data or order breaks behavior | Generate examples against a property, fuzz a parser, or compare action sequences with a model or independent implementation. | Save the failing input or seed and version. Compare equal workloads. Preserve the smallest counterexample. |
| Suspect weak tests | Mutate the relevant condition in a disposable copy. | A passing baseline and a failure for the intended reason. Surviving mutations may be equivalent. |
| A property needs stronger assurance | If explicitly selected, follow .handoff/formal.md. Otherwise name the question. | State assumptions, bounds and model-to-code gaps. No solver required by default. |
| Failure after retries or restarts | Use isolated state, control scheduling and inputs, replay the sequence and check an invariant at the affected boundary. | Differentiate a simulated event, a real restart and production telemetry. |
| Latency or rollout risk | Compare repeated equivalent work, output, variability and traces. Review authorized flag and canary criteria with the owner. | Missing baseline or signal leaves the claim open. No production changes during verification. |
| Feedback is slow or unreliable | Select a fast failing check, retain independent full CI, isolate mutable state and pin inputs. Use a sandbox where available. | Repeat from fresh state. A temporary directory provides no isolation from credentials or the network. |
| A product choice remains | Present the observable alternatives and consequences to its owner. | Keep the decision near its behavior. Judge the skill on held-out tasks before adding prose. |

Separate setup failure, stale navigation, broken tooling and product failure. Keep expected results independent of the implementation. Preserve sanitized evidence outside disposable state. Clean up only owned resources.
