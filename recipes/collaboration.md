# Collaboration — optional candidate route

- Result: distinct work ownership, durable handoffs and optional message/wake transport. Can be used manually or layered on a qualified shared service.
- Plan: select assigned tasks, explicit scope and current authority; distinguish advice, durable task assignment, ordinary message and intentionally directed wake.
  - Avoid waiting for peers without real dependencies.
- Connect optional inbox/routing service only after verifying identity, delivery/wake behavior, access and cost. A generic link is not actual delivery proof.
- Verify: two distinct actors work independently, one handoff is consumed and leads to an observable action, collision/denial and recovery are checked. A no-wake note must not become an unintended assignment.
  - Preserve open disagreements and exact source.
- Optional [local inbox](../docs/local-inbox.md): tested trusted-local message and receipt ledger for one machine, no connectors.
  - It stores both note and directed wake intent, but dispatches neither.
  - Recipient labels are not authentication.
- Optional [authenticated inbox](../docs/inbox-http.md): local HTTP transport over the same ledger, recipient-specific scoped access, no registry mutation or wake dispatch.
- Status: manual method and local inbox available; authenticated loopback transport locally exercised. Remote secure deployment, actual external delivery and wake transport remain candidates.
