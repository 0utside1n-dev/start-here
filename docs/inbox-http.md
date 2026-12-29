# Authenticated inbox HTTP transport — optional local candidate

- Outcome: independent HTTP clients use the existing private SQLite message and receipt ledger.
- Requirements: Python 3.10+, a private existing ledger and identity configuration, loopback access.
  - No Git, Sheets or Worker registry prerequisite; use the chosen authoritative task record separately.
  - This is an explicit local opt-in, not a new master, hosted remote service or installed connector.
  - Do not expose the Python HTTP server directly to the Internet. An actual remote deployment requires a qualified HTTPS/gateway, protected runtime, rate/availability controls, identity provisioning and explicit authority.

## Private identity configuration

- Generate each caller's high-entropy random bearer separately, outside the kit. Do not share the token or commit it or its verifier.
- Save the private configuration outside source and the ledger backup; each entry contains:
  - actor: stable label; unique.
  - token_sha256: digest of that caller's bearer; unique.
  - tasks: exact allowed task identifiers; no wildcard.
  - send_to: exact allowed recipient identifiers; empty means no send.
  - receipts: true only for callers permitted to acknowledge or report action.
- No implicit role escalation. Recipient and sender must both be configured for the task and the sender must explicitly list the recipient.
- Each request rereads current identity configuration, and each POST checks again after reading the body. Update it atomically with the existing private administrator's approval. Invalid configuration refuses access. Revocation applies to subsequent checks, not necessarily to an already-admitted in-flight write; stop accepting requests and reconcile outstanding operations for immediate access changes.
- Configuration does not grant authority over a task or a right to send outside its declared scope.

## Run and use locally

- Initialize an isolated trusted-local ledger using [the existing ledger instructions](local-inbox.md). Do not replace an existing task registry or overwrite a database.
- Start optional loopback transport from kit root: `python3 tools/inbox_http.py /private/inbox.sqlite /private/actors.json`.
  - It binds only 127.0.0.1, chooses an available port by default and emits the assigned port without secrets.
  - Stop after use; it is not a production daemon.
- Send authenticated JSON requests, with separately provisioned Authorization Bearer header and Content-Type application/json for POST.
  - GET /v1/capabilities: own identity and scopes.
  - GET /v1/inbox: own addressed messages and receipts limited to current tasks; no arbitrary recipient query.
  - POST /v1/messages: exact message contract, sender must match identity; new ID is sender:task:local-id.
  - POST /v1/receipts: exact receipt contract, addressed actor and acknowledgement before action report; new receipt ID is actor:task:local-id using the addressed message task.
  - Reserve these actor/task prefixes for transport writers; a caller cannot test foreign-scope IDs by inserting them. Existing local message IDs remain readable as addressed. Keep local filesystem writers trusted and do not reuse identity labels for another person.
- Codes: 201 newly stored, 200 exact retry/readback, 401 missing/invalid identity, 403 outside explicit scope, 409 invalid/conflicting record, 503 unavailable.
  - Preserve exact IDs. On ambiguous response, reopen own inbox or retry only the exact immutable operation; do not report an action until actual evidence is observed.
- Both note and directed wake intent return wake_dispatched=false; no scheduler, external wake, registry writes, or delivery claims.
- Restore: with the service stopped, back up the closed SQLite ledger and reopen a separate copy, compare exact messages and receipts. Provision authorization separately; never expose token material in evidence.
- Tests: `python3 -m unittest discover -s tests -p test_inbox_http.py -v` from full source or its selected bundle.
  - Actual local TCP, independent client subprocesses, real SQLite persistence; scope, competition, changed ID, receiver effect, revocation and backup restore exercised.
  - No actual remote TLS/gateway, production load, independently provisioned external identities, cross-provider consumer or wake dispatch established.
