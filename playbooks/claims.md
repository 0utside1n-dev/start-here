# Claims and collaboration

- Trigger: task admission/resume, overlapping writers, split, release, stale claim.
- Inputs: authoritative state, exact holder, dependency receipts, blocker, revision, route.
- Output: verified claim or refusal; independent work remains eligible.

## Eligibility

- Ready = not_started + all true dependencies Done + no blocker + no active conflicting claim.
- In progress → same verified holder only; otherwise no claim.
- Blocked → specific cause, actor/return trigger; clear only when evidenced.
- Done → not editable as open work; correction/new follow-up under authority.

## Claim route

| Route | Mechanism | Limitation |
|---|---|---|
| Manual/files | Designated writer, current revision, explicit handoff | No enforced exclusion |
| Sheets | Designated writer and readback | Protections/formulas are not transactions |
| Git | One-parent conditional publication + replay + verified claim revision | Trusted writers; no force/history rewrite |
| Worker | Authenticated role/actor + task scope + guarded atomic admission | Qualify actual runtime first |

- Before write → reread exact current claim/revision.
- After write → verify saved actor and claim ID.
- Conflict → loser does not act; read new state; retry only unchanged independent operation if eligible.
- Uncertain/stale claim → current registry, latest handoff and owner policy; never steal or silently expire.
- Release/checkpoint → append reason and next action; preserve results and evidence.
