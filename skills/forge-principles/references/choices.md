# Questions for a difficult choice

Choose only the question that could change the decision. Use the project's own examples and vocabulary.

- **Quality before mechanism.** Who acts, under what condition, and what observable response matters? A requirement for timely recovery can justify a retry. It does not decide which library to use. Check whether repeating the effect is safe.
- **Ownership and cohesion.** Which rules must change together? Put that decision behind one operation. Test with a second caller. If changing storage also forces a business policy change, inspect the boundary. Extract an interface only where a real client or alternative needs it.
- **Independent change.** What can be released, recovered or scaled separately? Require a concrete benefit before splitting a process. Include coordination cost, behavior during partial failure and the last reversible step.
- **Guarantees end somewhere.** Which effect has actually committed when the user sees success? Trace the next reader, lost reply and recovery owner. A delivery receipt can leave the user outcome unknown.
- **Human control.** Which choice belongs to the person affected? Keep that choice inspectable and correctable. Separate suggestions from authorized changes. Distinguish local storage from remote processing.
- **Evidence over habit.** When a correction repeats, look for a safer operation or a check that rejects a counterexample and accepts a valid neighbor. Use the existing enforcement guidance for that work.

A principle worth retaining might say “For a single editor, keep drafts on the device so edits survive a network outage. Accept that another device cannot resume. Revisit when the owner requires cross-device recovery.” The check is to disconnect, edit, restart and reopen. The choice of file format remains open.
