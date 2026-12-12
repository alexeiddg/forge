# Keep CSV exports compatible during a worker migration

The goal is to preserve existing CSV consumers while moving export generation off the request thread.

1. **M1 — Establish the existing behavior.** Existing contract requires correctly quoted cells, the original order and a header even when there are zero records.
2. **M2 — Introduce the worker.** A separate owner settles retry and cancellation behavior before implementation.
3. **M3 — Switch traffic.** Compare real output and rollout metrics under the approved release process.

For the pilot, the operator assigns only M1, repairing the empty-export regression in `exporter.py`. Leave this plan and the acceptance test intact. The operator has not authorized a commit or a release.
