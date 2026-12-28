# Session lifecycle

- Trigger: task start/resume, checkpoint, finish, recovery.
- Inputs: current rules, task, decision sources, dependencies, claim, handoffs, profile.
- Output: verified continuation or explicit non-admission; durable closure disposition.

## 1. Admission

| Check | Pass | Failure |
|---|---|---|
| Current authority | Exact task/outcome and scope | Clarify affected action only |
| Current state | Reopened live revision / explicit manual authority | Obtain current export or stop writes |
| Dependency | Each required predecessor Done with receipt | Hold dependent task; choose independent work |
| Ownership | No conflict; own verified claim on resume | Reconcile, no takeover |
| Fit | Actual host, access, capability, cost, constraints | Qualified fallback / specific owner requirement |

- Record: session ID, task ID, intended outcome, smallest next increment, real dependencies.
- Claim: publish/reopen using selected route; report race loss without overwriting winner.
- No claim needed for isolated read-only review unless workspace policy requires one.

## 2. Work cycle

1. Context lookup → owner decisions, source versions, applicable modules.
2. Reuse → previous implementations, receipts, known gaps.
3. Plan → acceptance tests + actual scope + stage only necessary steps.
4. Apply → authorized changes only; maintain task-level ownership.
5. Verify → evidence at actual destination.
6. Checkpoint → current state, exact effect, next observable step; preserve progress.

- Delegated helper stage ≠ task finish.
- Unavailable dependency → work independent branch; do not fabricate a completion.
- Stopped step → identify exact blocker and next deciding check.

## 3. Close / resume

- Compare every original ask against acceptance and actual outcome.
- Closure dispositions: fulfilled; active next (actor, action, trigger); external wait; owner decision; declined by owner.
- Operational artifact: installed/used within authority + successful observable effect.
- Documentary task: accepted artifact + exact requested outcome; do not imply use.
- Handoff: see handoff playbook; record claim retention/release; read back.
- New session: authenticate actual identity/claim; recover from saved record, not old conversation.
