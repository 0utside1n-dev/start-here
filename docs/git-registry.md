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
  - Replay validates order, hash linkage, unique operation IDs and task/record invariants. A malicious writer can rewrite a whole chain; Git history and trusted publication, not hashes alone, protect append-only history.
- Same ID and same payload = already applied, verified.
  - Same ID, different payload = refused. A new task revision refutes a previously staged overlapping task edit.
  - Missing dependency/cycle or invalid state = refused.
- No automatic claim timeout; an abandoned claim needs the owning actor's verified release or a deliberate owner-authorized recovery outside this preview.
  - Do not impersonate a prior actor.
  - This limitation is a reason to choose a real transactional service for unattended collaboration.

| kind | task / expected_revision / claim_id | data |
|---|---|---|
| create | new task ID / null / null | outcome, done_when, next, depends_on (existing task IDs) |
| claim | available task ID / current integer / null | empty object; prerequisites must be done |
| progress | active task ID / current integer / verified claim ID | handoff |
| complete | active task ID / current integer / verified claim ID | handoff, with nonempty evidence; releases claim |
| release | active task ID / current integer / verified claim ID | handoff; returns task to not_started |
| block | active task ID / current integer / verified claim ID | handoff, open states blocker; releases claim |
| unblock | blocked task ID / current integer / null | reason, next |
| dependencies | unclaimed not-started task ID / current integer / null | depends_on (existing task IDs; cycles refused) |
| decision | null / null / null | id, time, owner_words, scope, status (proposed/adopted/declined/superseded), optional supersedes |
| context | null / null / null | id, path, purpose, read_when (text or list), version, optional trust/status/supersedes (ID or list) |

- Handoff object: id, time (ISO 8601), verified, evidence, open, next, authority.
  - Each field is nonempty text.
  - Use an explicit "none" where appropriate; the publisher checks structure, not truth of evidence or authorization.
  - Actor, task and event are filled from the validated operation.
  - Decision/context entries are appended and corrections reference the superseded ID; context lifecycle follows the [portable contract](records.md) including draft and revocation. Entries never authorize actions on their own.
  - Export includes claim and revision metadata; preserve it until a consciously verified migration resolves claims.

- SQLite tables: records (all JSON), tasks, dependencies, operations, metadata; ready view filters completed dependencies.
  - Projection verifies integrity, tip and record payload readback.
  - Never commit the SQLite file; rebuild into a new path. A normal chat can resume from the JSON export plus relevant evidence and scope.
  - To import a previous store later, validate and reconcile all records; no automatic live import yet.

## Connected publication

- See [the exact Git-data connector procedure](github-connected-registry.md). A non-force update is fast-forward-only, not an unrestricted compare-and-swap operation.
  - Use one parent, verify actual branch and immutable history, refuse changed observed history; never revert or merge event chains.
