---
name: forge-impact
description: Review what could break across callers, persisted data or deployments before a proposed change or migration.
---

# Look beyond the edited caller

State the behavior that changes and the assumption that makes it safe. Trace backward to another writer or caller and forward to the reader that would experience a failure. Follow indirect contracts where relevant, such as serialized fields, persisted rows, queue consumers, dependency defaults or mixed versions during rollback.

Pick the most consequential plausible break. Cite the actual path, triggering condition and user effect. Exercise the shared operation with that consumer and a valid neighboring case when permitted. Compare before and after with the same inputs. For a migration check old data or an old client against the new path.

Separate confirmed failures, cleared risks and unverified assumptions. A search with no matches cannot rule out external callers. If verification would require unauthorized changes, give the smallest check that would settle the claim. Do not expand the assignment to fix every caller.

For a migration, freeze the same examples at both public boundaries. Include omitted, empty and valid values if they differ. Compare business outcomes, side effects and what the user sees. A successful dispatch may still leave completion unknown. Record discrepancies before proposing a policy change. Check old data and events already in flight. If ordering or duplicate delivery matters, consult `.forge/principles/retries.md`. Identify the last safe rollback point and the evidence needed to proceed. A review remains read-only.
