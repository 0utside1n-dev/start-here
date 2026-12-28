# Handoff

- Trigger: start/resume, checkpoint, interruption, assignment, finish.
- Inputs: current authoritative task, claim, owner decisions, actual evidence.
- Output: append-only, verified continuation record.

## Handoff outline

- ID / task / timestamp / actor / event / authority.
- Outcome and done-when; current status and claim disposition.
- Verified effects: artifact IDs, versions, receipts, actual results.
- Unresolved: blockers, incomplete checks, conflicting evidence, remaining asks.
- Next: actor, actionable step, relevant context/source, return condition.
- Restrictions: exact current decision reference; no broad permission.

## Delivery and continuation

1. Save and reopen the handoff; preserve originals with append correction.
2. Distinguish stored, delivered, acknowledged/read, consumed, action reported and verified effect.
3. Note ≠ urgent wake request; neither grants task ownership.
4. Next session finds current source and verifies task, claim, decisions, checks and next step.
5. No tool → return proposed handoff; designated owner saves/reopens.
6. Required actual use → independent consumer opens and acts in scope; compare resulting evidence.
