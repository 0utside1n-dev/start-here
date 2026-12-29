# Local inbox — optional trusted-local practice route

- Purpose: a durable sidecar message and receipt ledger, **not** a task registry or authorization service.
- Prerequisites: one local machine with Python 3.10+ and its bundled SQLite; a private directory with suitable filesystem access.
  - Keep the database out of Git and synchronized network folders.
  - Local caller labels are not authenticated and all processes with filesystem access are trusted.
  - Remote and cross-provider access needs a separately verified route.
- Authority: retain the chosen task registry. A message is never a task claim, approval, assignment or permission to perform an external action.
  - Check the authoritative task, current scope and claim before acting; write task progress/handoffs there.
- Create only a new private database.
  - The CLI refuses to overwrite.
  - No install, account, connector, daemon, credentials, notification, wake API or network call is involved.

## Record contract

| Record | Fields | Meaning |
|---|---|---|
| Message | id, sender, recipient, kind, time, task, body | Immutable addressed text; kind note or directed_wake_intent |
| Acknowledgement | id, message_id, actor, kind, time, evidence | addressed actor reports having read and checked it |
| Action report | same receipt fields, kind action_reported | addressed actor reports action and a task-registry receipt or result reference; requires acknowledgement first |

- All fields are nonempty bounded text; time has explicit timezone, IDs are stable. The IDs of a message and its receipts are independently stable.
- An identical retry returns already_present; changed content for the same ID is refused.
  - At most one acknowledgement and one action report for a message.
  - Correction or additional action is a new message with a visible reference to the original.
- The recipient filter is for convenience only, not an access boundary.
- A note has no wake intent; a directed_wake_intent is a request only.
  - Both return wake_dispatched=false.
  - Listing messages does not claim they were delivered or acknowledged.
  - Record evidence only after actual lookup and consumer action.
  - Do not call an action report verified unless its referenced result was independently reopened.
- SQLite serializes same-machine writes; append-only triggers reject ordinary updates/deletes.
  - Anyone with control of the database remains trusted.
  - This is not a distributed inbox, not an authenticated permission boundary, and not a substitute for a real transport.

## Practice (no external services)

- From the kit root, with a private existing directory:

    python3 tools/inbox.py /path/to/private/inbox.sqlite init

- Save this fictional example as a private message.json (or use distinct actual task and session IDs after checking authority):

```json
{"id":"M-1","sender":"session-a","recipient":"session-b","kind":"note","time":"2026-06-06T10:00:00Z","task":"T-002","body":"Review the saved draft only. Do not send."}
```

    python3 tools/inbox.py /path/to/private/inbox.sqlite post /path/to/private/message.json
    python3 tools/inbox.py /path/to/private/inbox.sqlite list session-b

- Fresh recipient: locate current task and restrictions, check this message and now save a separate acknowledgement JSON with id R-1, message_id M-1, actor session-b, kind acknowledged, time and evidence.
  - Use the receipt command and verify readback.
- If the authorized task actually proceeds, save/read back its handoff in the selected task registry.
  - Record a second receipt with distinct id R-2, kind action_reported and evidence referencing that observed handoff.
  - Do not assume that the message was sufficient authority.

    python3 tools/inbox.py /path/to/private/inbox.sqlite receipt /path/to/private/receipt.json
    python3 tools/inbox.py /path/to/private/inbox.sqlite list session-b

- Verify from a fresh process: one message, exact receipt IDs, preserved original text, no wake dispatched.
  - Retrying exactly is safe; changed payload and false recipient labels fail.
  - The app cannot authenticate the person behind a label.
- Manual fallback: keep a private single-writer journal of the same messages and receipts with exact IDs, time and evidence.
  - If the recipient cannot write, it returns a proposed receipt for the authorized writer to save/reopen.
  - There is no implicit delivery or acknowledgement.
- Back up the closed database using a private verified copy or SQLite backup API; reopen a separate copy and compare messages/receipts.
  - Never commit the live database or its sidecars. A real transport or Worker inbox must independently qualify authenticated identities, addressing, delivery, idempotency, no-wake vs wake behavior, recipient uptake, replay and restore.

## Observed local qualification

- Synthetic note posted and reopened; a separately invoked fresh-context assistant received only the note and saved fictional artifact, checked its draft-only constraints, recorded acknowledgement and an action report, then the coordinator reopened and compared both receipts.
  - An isolated SQLite backup was reopened with an identical message/receipt view.
  - The assistant was invoked independently by the coordinator, not woken by this local inbox.
  - This is same-provider fresh-context use, not authenticated identity, external delivery or cross-provider proof.
- Concurrent same-ID retries, changed payload rejection, recipient-label checks, action-before-ack refusal and no-wake output tested with local SQLite.

## Optional authenticated transport — local candidate

- The [loopback HTTP adapter](inbox-http.md) reuses this ledger with explicit authenticated identities and scope; qualify actual remote transport separately.

- Authenticated recipient-specific reads and role-scoped sends/acknowledgements/action reports are locally implemented in the optional adapter; external gateway and deployment remain unverified.
  - Persist transport receipt separately from actual recipient read, and wake request/acceptance separately from observed fresh-session activity. A no-wake note must never invoke a wake adapter.
- After an uncertain transport response, reconcile by stable operation ID; if the service has neither lookup nor idempotency, keep the result unknown and do not blindly retry.
  - No exactly-once external effect is implied.
- An action report references the selected authoritative registry or an independently reopened artifact.
  - Task changes and inbox receipts may commit separately: recover by checking the actual task operation before retrying. A message never changes the authority.
