# Portable records — format 0.1

- One authoritative store at a time. Others are read-only copies/exports until an explicit verified cutover.
- IDs are stable strings unique within the workspace, not physical row numbers. Preserve them across exports and storage changes.
- Time: ISO 8601 with offset or UTC; mark approximate if the clock is unavailable.
- Status and import invariants:
  - not_started: no owner, claim ID or blocker; eligible only with every dependency done.
  - in_progress: nonempty owner and every dependency done; transactional adapters additionally require a valid claim ID. Legacy/manual records may omit claim ID.
  - blocked: nonempty blocker and no owner or claim ID.
  - done: nonempty evidence receipt, every dependency done, no owner, claim ID or blocker.
  - Invalid combinations, missing/duplicate prerequisites and cycles: refuse validation/import; retain source for deliberate reconciliation. Do not silently clear an old claim, mark a prerequisite done or rewrite evidence.
- Dependencies: explicit task IDs; avoid fake prerequisites. A blocked or missing dependency is not ready. A dependency cycle is invalid.
- Handoff: stable ID, task ID, time, actor, event, verified actions/evidence, remaining work, next action and authority scope.
  - Append corrections with a reference instead of rewriting history.
- Decision: stable ID, date, owner words or reference, exact scope, status and supersession.
  - Distinguish owner authorization from assistant interpretation and a proposed choice.
  - Optional recovery binding: an adopted task-scoped decision may bind task, prior_owner, claim_id, expected_revision and authorized_actor. The recovery handoff preserves those fields and decision_id. See the Git operation contract; this records exact authorization, not authenticated owner identity.
- Context: stable ID, path/reference, purpose, action trigger, version and optional trust/lifecycle status. A context card is not a permission grant.
  - Trigger: nonempty text or a nonempty list of distinct text values; exact action match selects a current adopted record.
  - Lifecycle (case-insensitive status, stored unchanged): candidate/draft/proposed = not selected; adopted/active/in_use (also legacy alias in use) = eligible for exact-action navigation; revoked/superseded = inactive. Missing status = legacy lookup-only; verify current authority before relying on it.
  - Append a new stable ID for each transition; optional supersedes is one prior ID or a list of distinct prior IDs. Draft replacements do not retire existing records. Adopted, revoked and superseded records retire explicitly referenced prior IDs; a later revocation never silently revives an older source. No conflicting direct replacement, forward/unknown reference or duplicate ID. To adopt a proposed replacement, reference both its draft/candidate and each active predecessor identified through its proposal chain. A stale proposal cannot replace an already-retired version; reconcile against the current source first.
  - Treat lifecycle as navigation, not proof of authority; reconcile invalid data at its source, not by rewriting history.
- Profile: selected capabilities, observed state/receipts, storage authority, private destination references. No tokens or credentials.
- JSON export: keep schema version, all collections and original IDs; preserve unknown fields on migration.
  - Check duplicates, links and counts before adopting a new writer.
  - Take a recoverable backup first. A state-only import does not retain source operation receipts; archive and verify full history separately. See the [migration rehearsal](../playbooks/recovery.md).

- See `examples/event.json`.
  - The starter validator checks IDs, references, lifecycle, claim/dependency invariants, cycles and done-task receipts; it is not a transactional database or an access control system.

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
| Context | id, path, purpose, read_when (text or list), version | kind, status, supersedes (ID or list), source pin/hash, provenance, fallback |
| Profile | schema_version, workspace, authoritative_store, selected, observations, destinations | structured qualification receipt: host/account/target/route/scope, capability version, tested actions, check and expiry times, expected/actual effect, result; legacy text is historical |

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
