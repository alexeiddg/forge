# Choosing useful evidence

Identify what a caller can observe and what a broken implementation would do differently.

- A new capability needs a representative journey and its important failure case.
- A regression needs the same input on the broken and repaired paths.
- A refactor needs an observable behavior held constant across both revisions.
- A performance claim needs comparable workloads, correct output, actual work counts and noise estimates.
- A review needs an affected caller, a concrete consequence and evidence for the claim. Mark uncertainty.

Prefer an existing check. If the path is hard to find, record the entry point, prerequisites,
action, effect and cleanup in the existing project runbook when documentation is in scope.
Isolate shared state. Preserve sanitized evidence while removing only resources created by this run.
A broken driver, missing fixture and failing product are different diagnoses.
Report the tested revision plus any uncommitted changes that matter. Name any missing check.
A new outcome or changed inputs can invalidate earlier evidence. Preserve the expected result
unless its owner approved a change. A watcher’s status cannot supply an approval.
