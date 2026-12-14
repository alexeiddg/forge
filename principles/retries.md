# Recover after partial progress

Distinguish the intended action from an execution attempt. Identify the caller scope, stable request identity and the input version that gives it meaning. Define same request, conflicting reuse and deliberate new request. Decide how long that distinction must survive.

Walk the crash points before the effect, after the effect before acknowledgment, and on concurrent redelivery. Check durable state from another process. Where possible make the effect and duplicate check one conditional operation. Across separate systems choose a recoverable record and explicit reconciliation only when needed. Surface an unknown outcome if replay could duplicate an irreversible action.

Exercise duplicate, conflicting and new inputs. Check what the user receives and count actual durable effects. Include out-of-order completion when prior versions can return late.
