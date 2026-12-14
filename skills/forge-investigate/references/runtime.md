# Distinguish slow, stalled and lost work

Pick one user-visible operation. Bound the observation from input to the effect visible to that user. Establish revision, environment, workload, data size, cold or warm state and completion criterion. Check the measuring tool on a known fast or successful case. Avoid sensitive payloads.

For an intermittent failure correlate one attempt across the application, worker and final reader where present. Separate arrival time from execution time. Look for the last durable change before a timeout, lost reply, retry or restart. Match clocks before subtracting timestamps. Prefer a controlled pause or replay over arbitrary sleeps. A missing log may indicate missing telemetry.

For a slowdown choose the smallest signal that separates the hypotheses. Compare wall time with CPU samples for waiting, allocations with retained memory for growth, and request count with request duration for duplicated work. Inspect the expensive interval and follow its stack to the initiating user action. Check whether work can be removed, performed once or deferred without changing the result before adding concurrency or a cache.

Repeat the original workload under comparable conditions. Keep counts, units, spread, representative trace locations and correctness checks. Compare a neighbor to catch shifted cost. If noise masks the effect, report inconclusive. Do not extrapolate a local timing to production.
