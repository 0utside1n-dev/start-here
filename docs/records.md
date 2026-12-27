# Portable records — format 0.1

- One authoritative store at a time. Others are read-only copies/exports until an explicit verified cutover.
- IDs are stable strings unique within the workspace, not physical row numbers. Preserve them across exports and storage changes.
- Time: ISO 8601 with offset or UTC; mark approximate if the clock is unavailable.
- Status: not_started, in_progress, blocked, done. A blocker has a reason and next check; a done task has an outcome receipt.
- Dependencies: explicit task IDs; avoid fake prerequisites. A blocked or missing dependency is not ready. A dependency cycle is invalid.
- Handoff: stable ID, task ID, time, actor, event, verified actions/evidence, remaining work, next action and authority scope. Append corrections with a reference instead of rewriting history.
- Decision: stable ID, date, owner words or reference, exact scope, status and supersession. Distinguish owner authorization from assistant interpretation and a proposed choice.
- Context: stable ID, path/reference, purpose, action trigger, version and trust status. A context card is not a permission grant.
- Profile: selected capabilities, observed state/receipts, storage authority, private destination references. No tokens or credentials.
- JSON export: keep schema version, all collections and original IDs; preserve unknown fields on migration. Check duplicates, links and counts before adopting a new writer. Take a recoverable backup first.

See `examples/event.json`. The starter validator checks basic IDs, references, statuses, cycles and done-task receipts; it is not a transactional database or an access control system.

## Git-backed storage

The [Git event format](git-registry.md) uses these same collections and IDs, adding revisions and claim IDs during replay. A local SQLite projection is not authoritative. Exports remain portable. The Sheets installer can seed a newly created workbook from a validated portable export; live cutover remains unqualified.

## Sheets-backed storage

See [installer contract](sheets-registry.md) for the seven-tab mapping, checked export and restore. Unknown fields are retained in JSON text columns. The default single-writer route and warning-only formula protections are advisory, not transactional claims.
