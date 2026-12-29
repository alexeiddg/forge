# Rehearse the uncertain interaction

Choose the decision the engineer needs to feel, such as whether a retry might be mistaken for a new order. Skip this step for settled flows, a straightforward fix or a discussion without artifact scope.

For an authorized prototype, build one self-contained HTML file in `.forge/local/prototypes/` or the requested location. Use synthetic fixtures, native controls, accessible focus and no external requests. Label it as a proposed experience. Keep the domain choices editable. Give it a reset and enough state to complete the real decision, including a meaningful error, back or retry path and recovery. Avoid building the backend. For an existing system map use forge-understand.

Open it locally where permitted. Exercise keyboard interaction, the primary path and failure recovery. Check narrow screens and console errors. Report what you could not exercise. Give the engineer the file and one concrete scenario. Ask which behavior felt wrong and why. Iterate before treating a consequential choice as accepted. Silence leaves it open.

Carry the accepted input, expected outcome and rejected alternative into the plan once. Turn the example into an independent check against the implementation. Never treat a simulated response as runtime evidence. On drift, keep the useful example and label old versions superseded.
