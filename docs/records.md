# Portable records — format 0.1

- One authoritative store at a time. Others are read-only copies/exports until an explicit verified cutover.
- IDs are stable strings unique within the workspace, not physical row numbers. Preserve them across exports and storage changes.
- Time: ISO 8601 with offset or UTC; mark approximate if the clock is unavailable.
- Status: not_started, in_progress, blocked, done. A blocker has a reason and next check; a done task has an outcome receipt.
- Dependencies: explicit task IDs; avoid fake prerequisites. A blocked or missing dependency is not ready. A dependency cycle is invalid.
- Handoff: stable ID, task ID, time, actor, event, verified actions/evidence, remaining work, next action and authority scope.
  - Append corrections with a reference instead of rewriting history.
- Decision: stable ID, date, owner words or reference, exact scope, status and supersession.
  - Distinguish owner authorization from assistant interpretation and a proposed choice.
- Context: stable ID, path/reference, purpose, action trigger, version and trust status. A context card is not a permission grant.
- Profile: selected capabilities, observed state/receipts, storage authority, private destination references. No tokens or credentials.
- JSON export: keep schema version, all collections and original IDs; preserve unknown fields on migration.
  - Check duplicates, links and counts before adopting a new writer.
  - Take a recoverable backup first.

- See `examples/event.json`.
  - The starter validator checks basic IDs, references, statuses, cycles and done-task receipts; it is not a transactional database or an access control system.

## Git-backed storage

- The [Git event format](git-registry.md) uses these same collections and IDs, adding revisions and claim IDs during replay. A local SQLite projection is not authoritative.
  - Exports remain portable.
  - The Sheets installer can seed a newly created workbook from a validated portable export; live cutover remains unqualified.

## Sheets-backed storage

- See [installer contract](sheets-registry.md) for the seven-tab mapping, checked export and restore.
  - Unknown fields are retained in JSON text columns.
  - The default single-writer route and warning-only formula protections are advisory, not transactional claims.

## Operational field map

| Record | Required working fields | Optional extension (portable extra fields) |
|---|---|---|
| Task | id, outcome, done_when, status, owner, depends_on, receipt, blocker, next | exact owner source, scope, expected checks, parent, priority, model, disposition |
| Handoff | id, task, time, actor, event, verified, evidence, open, next, authority | operation/revision, claim disposition, consumer receipt, corrections |
| Decision | id, time, owner_words, scope, status | owner source, interpreted/proposed, supersedes, exact approval conditions |
| Context | id, path, purpose, read_when, version | kind, status, source pin/hash, provenance, fallback, replacement |
| Profile | schema_version, workspace, authoritative_store, selected, observations, destinations | capability evidence, target, capability_version, tested actions |

- Legacy-compatible: optional extra fields remain optional; basic format version unchanged.
- Readiness: not_started, no owner/claim/blocker, every explicit dependency done with evidence.
- Claim/authorization: backend-specific enforcement; actor label and decision text alone do not authenticate a person.
- Optional higher-complexity record sets: ideas, concerns, schedules, approval requests, findings and review journal.
  - Ideas: owner suggestion, not committed work.
  - Concerns: specific risk/conflict, affected action, evidence and accountable resolution.
  - Schedules: exact trigger, cadence, action scope, enabled state, last receipt, stop/expiry.
  - Approval requests: exact action/target/conditions, owner response and effect; not a grant until verified.
  - Findings: one checkable claim, source class, exact locator/version, evidence, disposition.
  - Review journal: exact revision/claim, checks, accepted/rejected finding and reason.
  - Status: design extensions; optional; not dedicated implemented tables in current adapters. Preserve through linked private artifacts or supported optional fields; do not infer scheduling/approval enforcement.
