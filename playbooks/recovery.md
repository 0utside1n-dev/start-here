# Recovery and storage changes

- Trigger: partial failed write, stale authority, export/import, revoke, migration, restore.
- Inputs: current source, intended operation, current revision, prior verified backup, authority decision.
- Output: known state, restored candidate, or explicit blocked action.

## Recover

- Stop affected write; preserve existing history, staged operation and exact error.
- Reopen authoritative target; inspect actual result, operation ID, integrity and ownership.
- Same operation already applied → verified receipt; do not duplicate.
- Missing effect → retry only after actual eligibility/read/write scope confirmed.
- Divergent history, mismatched identity, unreadable target → no force or blind overwrite; reconcile.
- Rollback: scoped reversal/correction or isolated restore; no silent event-history deletion.

## Export / migrate / revoke

1. Export portable records; validate schema, IDs, relations, unknown fields, counts and evidence.
2. Preserve independent recoverable backup; restore into isolated target; replay and compare exact state.
3. Freeze previous authoritative writer; release/reconcile active claims; select new authority explicitly.
4. Qualify target: read/write/denial, collision/retry, independent continuation and restore.
5. Switch only after verified cutover; retain rollback path. Old authority read-only.
6. Revoke unused access; check actual denial, invalidate affected observations; retain unrelated routes.
7. Keep private records and secrets separate; retention/deletion follows explicit owner policy.
