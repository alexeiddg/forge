# Check changed boundaries

Choose only affected rows, plus mandatory project controls. Use approved isolated fixtures. Follow the action through the real enforcement point to what another user or operator can observe.

| Change | Discriminating check |
| --- | --- |
| Identity or shared resources | Trace trusted identity to the resource and action, including deferred work. Pair an allowed request with the wrong role, another tenant and a different unauthorized resource within the same tenant where applicable. Inspect returned data, durable writes and downstream effects on denial. |
| Concurrent edits or retries | Exercise both orderings with independent clients at the same starting version. Check the losing caller's result and final state. Distinguish staged stale writes from truly overlapping calls. Interrupt a write and retry where relevant. Check escalation or recovery for stuck work. |
| Support and diagnostics | Use a synthetic marker across relevant success and failure outputs, including secondary diagnostics. Check both absence of sensitive values and presence of useful recovery signals. |
| Load, fan-out or shared capacity | Compare equivalent workloads against a baseline and agreed limits. Include overlapping callers and an unaffected neighbor. Measure errors, latency and constrained resources. Separate a local estimate from target-environment evidence. |
| Shared contract or migration | Check an existing caller, persisted data, mixed versions and rollback as applicable. Look beyond successful dispatch to the final consumer. |

For a consequential dependency, exercise denial, missing context, partial completion or outage as applicable. Trace what happens after the response. Check queues, retries, stored artifacts, caches, logs and fallback permissions where relevant. For a protected action, lack of a trustworthy decision must never expand access. Verify a legitimate request still works after recovery. Test actual effective resource permissions in an authorized isolated environment where required. Local simulations leave that assurance open.

For release-sensitive changes name the affected users, observable stop condition, recovery owner and last reversible point. For recurring escapes add a regression at the earliest reliable boundary. Reuse existing checks. When a test could pass without exercising the control, demonstrate a failing control in a disposable fixture if permitted. Never weaken live protections. A missing environment, policy decision or capacity target stays explicit. Give the smallest safe next check.
