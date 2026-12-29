# Git event format 0.1

- This is a storage envelope around [portable records](records.md), not a new competing task format.

- Base: portable record object with `registry_format: git-events-0.1`.
  - Generated empty.
  - Task revision begins at 0; an active task has the publisher's recorded actor and claim ID.
- Operation: exactly `op_id, actor, time, kind, task, expected_revision, claim_id, data`.
  - The staging JSON belongs outside published records until validated.
  - IDs: letters, digits, hyphen and underscore, max 80 ASCII characters, starting with alphanumeric.
  - Use a random unique ID per intended operation.
  - Actors are stable session labels, not trusted credentials.
  - Time is ISO 8601 with timezone; it is a reported time, not a trusted server clock.
- Envelope: `sequence` is a contiguous integer starting at 1, `previous` is SHA-256 of the preceding canonical JSON (or base for the first event), `operation` is the exact staged JSON.
  - Filename is eight-digit sequence, hyphen, operation ID, .json.
  - Canonical JSON is sorted keys, Unicode, two-space indent, trailing newline, UTF-8.
  - No changes to earlier envelopes.
  - Replay validates order, hash linkage, unique operation IDs and task/record invariants. A malicious writer can rewrite a whole chain; Git history, trusted prior receipts and trusted publication, not hashes alone, protect append-only history.
- Same ID and same payload = already applied, verified.
  - Same ID, different payload = refused. A new task revision refutes a previously staged overlapping task edit.
  - Missing dependency/cycle or invalid state = refused.
- No automatic claim timeout; an abandoned claim needs the owning actor's verified release or the exact owner-authorized recovery described below.
  - Do not impersonate a prior actor.
  - The designated publisher is trusted; use a separately qualified authenticated service for enforced role separation.

| kind | task / expected_revision / claim_id | data |
|---|---|---|
| create | new task ID / null / null | outcome, done_when, next, depends_on (existing task IDs) |
| claim | available task ID / current integer / null | empty object; prerequisites must be done |
| progress | active task ID / current integer / verified claim ID | handoff; optional concern (0.15+, exact current claim, see [portable extension](records.md)) |
| complete | active task ID / current integer / verified claim ID | handoff, with nonempty evidence; releases claim |
| release | active task ID / current integer / verified claim ID | handoff; returns task to not_started |
| recover_claim | active task ID / current integer / exact old claim ID | decision_id, handoff; release to not_started |
| block | active task ID / current integer / verified claim ID | handoff, open states blocker; releases claim |
| unblock | blocked task ID / current integer / null | reason, next |
| dependencies | unclaimed not-started task ID / current integer / null | depends_on (existing task IDs; cycles refused) |
| decision | null / null / null | id, time, owner_words, scope, status (proposed/adopted/declined/superseded), optional supersedes, recovery |
| context | null / null / null | id, path, purpose, read_when (text or list), version, optional trust/status/supersedes (ID or list) |

- Handoff object: id, time (ISO 8601), verified, evidence, open, next, authority.
  - Each field is nonempty text.
  - Use an explicit "none" where appropriate; the publisher checks structure, not truth of evidence or authorization.
  - Actor, task and event are filled from the validated operation.
  - Decision/context entries are appended and corrections reference the superseded ID; context lifecycle follows the [portable contract](records.md) including draft and revocation. Entries never authorize actions on their own.
  - Export includes claim and revision metadata; preserve it until a consciously verified migration resolves claims.

## Audited lost-claim recovery

- First verify the current claim, revision, prior holder, remaining work and actual owner decision. Prefer the normal holder release when available.
- The trusted publisher appends an adopted decision scoped exactly to the task with nonempty owner words and a recovery object containing exactly task, prior_owner, claim_id, expected_revision, authorized_actor. The binding must match the current active claim.
- The named recovery actor submits recover_claim with the same task, exact revision, old claim ID, decision_id and complete handoff. A missing, superseded (adopted/declined/superseded replacement), stale, wrong-actor or wrong-claim authorization is refused. A proposed or declined proposal alone does not revoke an adopted decision; an adopted replacement of a proposal that explicitly supersedes the grant also retires it. Explicit withdrawal should directly reference the adopted authorization.
- The result releases rather than transfers the claim, increments revision and appends a handoff recording the actual recovery actor, prior holder, old claim, exact decision and revision. Old claim mutations fail; a new claim must follow normal admission. This is not credential revocation: separately revoke and verify denial if the previous actor must be barred from future claims.
- Retain the decision, recovery event and resulting receipt. The adapter validates binding and append/replay, not owner identity, consent or the accuracy of supplied evidence. Existing event-format 0.1 readers need updated reducer support before replaying a recovery event.

- SQLite tables: records (all core and selected typed concern JSON records, not arbitrary top-level metadata), tasks, dependencies, operations, metadata; ready view filters completed dependencies.
  - Projection verifies integrity, tip and record payload readback.
  - Never commit the SQLite file; rebuild into a new path. A normal chat can resume from the JSON export plus relevant evidence and scope.
  - For isolated migration, compare archived/replayed source and candidate readback with the [recovery playbook](../playbooks/recovery.md); no automatic live import.

## Connected publication

- See [the exact Git-data connector procedure](github-connected-registry.md). A non-force update is fast-forward-only, not an unrestricted compare-and-swap operation.
  - Use one parent, verify actual branch and immutable history, refuse changed observed history; never revert or merge event chains.

## Optional cross-session history anchor (local Git publisher)

- After a verified `publish`, the result includes a private `anchor` with the exact destination-string digest, branch, commit, base-file hash and per-event-file hashes. If there was no prior anchor, it is trust-on-first-verified-observation, not proof of earlier history.
- Save with `--anchor-out NEW_PRIVATE_RECEIPT.json` in independently controlled private storage, outside the published repository; the helper creates a new file exclusively and reads it back. Retain the earlier receipt.
- In a later session, supply `--anchor PREVIOUS_PRIVATE_RECEIPT.json --anchor-out NEW_PRIVATE_RECEIPT.json`. Exact destination and branch must match. Before staging or retrying, the publisher requires the pinned commit to be an ancestor of the actual current branch and all pinned base/event bytes to be unchanged. A non-force descendant that rewrites an earlier event is also refused.
- A verified remote effect and a saved anchor are reported separately. If anchor save failed, retain the returned verified receipt privately and resolve local storage; do not blindly repeat the remote operation.
- Reconcile divergence with the owner and independently verified backup/history; never silently replace a trusted anchor to make a rewrite pass. Anchors are evidence, not server-side authentication; a writer with access to both stores can tamper. The caller must keep the anchor private, independent and trusted.
- The local anchor currently supports 40-character Git commit IDs only; SHA-256 Git repositories are not qualified. The connector route still verifies its observed prefix per operation; across-session ancestry/prefix checks must be supplied and qualified separately on the actual connector. No branch-protection or distinct-account enforcement is claimed.
