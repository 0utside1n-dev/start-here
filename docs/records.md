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
  - Concerns: optional typed append-only events; see the implemented extension below.
  - Schedules: exact trigger, cadence, action scope, enabled state, last receipt, stop/expiry.
  - Approval requests: exact action/target/conditions, owner response and effect; not a grant until verified.
  - Findings: one checkable claim, source class, exact locator/version, evidence, disposition.
  - Review journal: exact revision/claim, checks, accepted/rejected finding and reason.
  - Status: concerns implemented in selected local routes; the other record sets remain design extensions or separate research evidence packets. No dedicated tables or automated scheduling/approval enforcement. Preserve unsupported extensions through linked private artifacts or supported optional fields.


## Optional concern events — independently selectable

- Purpose: retain a specific risk, affected task, evidence, responsible actor and next step without a separate task tracker.
- Contract: optional top-level `concern_events_v1` list. Omit it entirely when not needed. Each event has a unique record ID, stable concern ID, previous event ID, task, actor, ISO timestamp, transition, issue, evidence, responsible and next.
- Transitions:
  - `opened`: concern ID equals event ID, prior is empty.
  - `updated` / `resolved`: prior is the current event ID of an open concern; same task.
  - `reopened`: prior is the current resolved event; same task.
  - Append only; no forward, stale, cross-task, duplicate or invalid transition. Each event carries current evidence and next action. The validator checks structure, not factual resolution.
- Ordinary/manual or Sheets: designated writer retains the list in the one private master; reopen the saved revision. The current Sheets extra JSON metadata supports exact round-trip; no dedicated concern tab or concurrent claim enforcement.
- Git/Worker: use the existing claimed task's `progress` operation, optional `concern` object. The reducer derives actor, time and task from the validated operation; the same revision, claim and backend role checks apply. No concern object accepted on completion, release, administrative decision or other operation.
  - [Concrete fictional operation](../examples/concern-progress.json); inspect actual claim and revision rather than replaying sample IDs.
  - Consumer view: the optional local `verify` result projects all current concerns, and `session` lists only those linked to the requested task. These are evidence/navigation, not a block, completion, owner decision or grant.
- Compatibility: readers/replayers must support 0.15 before the first concern-bearing Git or Worker event. Older readers may preserve optional snapshot fields without validating them, and older event reducers reject the new progress field. Preserve source history; do not downgrade an active writer or replay advanced history with an old reducer. Reconcile/export and verify before changing writer.
- Qualification: local Git append/replay, Sheets typed export and Worker reducer/HTTP tests; no connected concern write, remote deployment or new authorization. Never use an open concern as an automatic task gate; use the existing task blocker only when justified and authorized.
