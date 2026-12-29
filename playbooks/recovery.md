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
- Lost holder: inspect actual claim and prior handoffs. Prefer normal release; if unavailable obtain and record exact owner-authorized recovery bound to the old claim, revision and recovery actor. The Git/Worker adapters release it with an auditable recovery handoff; never impersonate the old owner or infer expiry. Separately revoke credentials when required. See [the recovery operation](../docs/git-registry.md#audited-lost-claim-recovery).

## Export / migrate / revoke

1. Identify source and isolated target by exact private references. Reconcile/release claims at source, then freeze previous authoritative writes and record the actual source revision.
2. Export the portable snapshot, validate schema/IDs/relations/readiness and preserve a complete independent source-history backup. Restore and replay that backup into an isolated source copy; compare actual restored export/history.
3. Prepare a read-only migration plan, review its only allowed normalizations (Git envelope and missing transactional defaults), and import into a **new isolated target** using its native adapter. Read its actual export and record the import revision. Reopen the frozen source, restored source and target; compare against the plan and archive.
4. Qualify the real target: read/write/denial, collision/retry, independent continuation and restore; use an isolated test workspace if testing writes would change the intended import. Verify again at the actual cutover. Old operation receipts remain in the original archive, not the new base; preserve the seam, do not retry staged old operations, and use new unique operation IDs.
5. Only the owner-authorized cutover enables the selected writer. Verify previous writers are disabled, target identity/scope is correct and the cutover is recorded. This helper cannot freeze or enable a writer.
6. To return to the former authority, first disable target writes, recheck its exact import revision and snapshot and reopen the unchanged original source. Obtain rollback authorization. If either side advanced, do not replay over or re-enable the stale source; reconcile and rehearse a new reverse migration from the latest authority.
7. Revoke unused access; check actual denial, invalidate affected observations; retain unrelated routes. Keep private records and secrets separate; retention/deletion follows explicit owner policy.

## Offline rehearsal

The local helper's migration-plan and migration-verify commands compare exact portable JSON snapshots (including unknown fields, stable IDs, ordering and readiness), observed store references/revisions and the actual source archive bytes. Plan and receipt contain private data or references; keep both outside public source and independent of the live writer. Provide the restored-source export from an actual isolated restore, never a copy of the live export presented as a restore. A byte hash binds the archive, not its completeness or recoverability. The operator must verify source/target readback, archive provenance and replay, exact current versions, native adapter acceptance and authority independently.

- See [local commands](../tools/README.md#offline-migration-rehearsal). The plan emits a candidate and performs no import.
- Local rehearsal uses a real Git event replay with archived/restored history, the offline Sheets source/export mapping, and the actual Worker normalizer and SQLite history readback. These are not a connected Sheets or Cloudflare migration, identity or freeze test.
