# How Forge keeps architecture walkthroughs tied to code

**Decision.** The engineer should be able to follow a user action from entry to observable result, inspect who can change the outcome, and return later knowing which parts need another look. Keep one skill. Load [the map guide](../skills/forge/references/map.md) for orientation and explanation. Let the same project checks serve implementation and review.

## What the research changes

| Practice | Consequence for Forge |
| --- | --- |
| OpenAI engineers [use Codex to locate logic and trace data across modules](https://openai.com/business/learn/how-openai-uses-codex/). Their [harness engineering account](https://openai.com/index/harness-engineering/) describes a short navigation layer, architecture overview and automated checks for documentation drift. | Start with a small system overview. Follow concrete writes and readers. Check cited files mechanically before trusting yesterday's picture. |
| Cursor describes [retrieving context on demand and diagramming important changes](https://cursor.com/blog/agent-best-practices) and [combining search with file reading](https://cursor.com/blog/semsearch). | Inventory the whole authorized scope by name. Search for the relevant business operation using the host's tools. Inspect the implementations. A manifest is a lead. An import alone does not establish a runtime call. |
| Lauren Tan's pstack separates [how a system works, its history and teaching](https://github.com/cursor/plugins/blob/main/pstack/docs/guide/03-understand.md). [Teach](https://github.com/cursor/plugins/blob/main/pstack/skills/teach/SKILL.md) follows the user's action in stages. [Why](https://github.com/cursor/plugins/blob/main/pstack/skills/why/SKILL.md) uses the decision record. [Statechart](https://github.com/cursor/plugins/blob/main/pstack/skills/statechart/SKILL.md) derives diagrams from a checked model. | Show one transition at a time over a stable component layout. Make failure paths selectable. Cite a record for intent. The walkthrough is an explanation. Only describe a property as proved when a separate model and proof warrant it. |
| Anthropic describes [retrieving references as needed](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents), [using HTML to explain unfamiliar code](https://support.claude.com/en/articles/14554000-claude-code-power-user-tips) and [removing unnecessary harness structure](https://claude.dev/blog/unhobbling-agent-harnesses/). | Store compact references. Render only on request. Keep ordinary questions read-only. No mandatory embedding service, new agents, repeated indexing or diagram refresh on every edit. |

These are design influences. The local JSON format, states and fingerprint checks are Forge choices.

## Which layer answers which question?

| Question | Primary evidence | Common mistake |
| --- | --- | --- |
| What exists? | Entrypoints, dependency wiring, migrations, configuration, infrastructure declarations. | Treating a declared resource as deployed. |
| What happens on this input? | Caller, guards, actual state owner, write, downstream consumer and failure behavior. Exercise a representative case when authorized. | Connecting services solely because their names match. |
| Why this decision? | Reviewed decision, change history or owner explanation. Mark assumptions explicitly. | Inventing a rationale from current code. |
| What still needs proof? | Reproducible check and observed result on identified inputs and revision. | Presenting a registered command or successful build as production evidence. |

## From a large repository to a usable explanation

1. Inventory top-level areas and likely manifests. Account for multiple workspaces, service entry points, scheduled tasks, event listeners, schemas, shared stores and deployment wiring. Review omitted groups. Scope vendor dependencies and other repositories explicitly. Record unknown owners and boundaries.
2. Sketch the system at the level of responsibilities. Pick the important user journey. Read both sides of each contract, including the retry, an alternate writer or the downstream reader most likely to be missed. If signal is thin, show the gap. Decide whether the user needs a short answer, a map or deeper reasoning about a design.
3. For a map, the agent distills this investigation into components and ordered steps. Code needs a source anchor, planned work a project reference, and open questions may lack references. Use smaller maps for deeper subsystems. Keep a single source for the facts behind the diagrams.
4. Forge resolves each literal fragment to one line. It captures hashes of referenced files, recipes and definition. Output includes explanatory text, file locations, check names, fingerprints and the rendering revision. It omits raw source excerpts and command arguments. Treat all content as private until reviewed. The self-contained page performs no network or code execution against the project.
5. Resume on the correct snapshot using its URL fragment. After changes, check the map in the checkout, inspect the diff and any new entry points, revisit affected claims, and render again. Record the reason for a changed invariant in the existing plan. Use the verification record for behavioral results. Neither belongs solely in an HTML file.

## Limits and adoption test

A fingerprint is a change detector. It matches bytes and cannot verify that a claim follows from those bytes. A moved declaration, unrelated edit in a cited file or ambiguous anchor can require review. A new file, external consumer, changed deployment flag or uncited dependency may escape detection. The HTML cannot monitor your working tree. The inventory is bounded and excludes ignored files and common tool/vendor paths. A human or agent still needs to identify relevant boundaries.

On a pilot, give a new session just the business question and permitted checkout. Ask it to identify the owner, a second consumer, the failure path and one unsupported claim. Check the explanation against actual files. Then change a cited guard, add an uncited consumer, and repeat. Expect a mechanical warning for the former and a fresh search for the latter. Compare correctness, time and context used against answering the same questions without a map. Keep the view where it measurably helps.
