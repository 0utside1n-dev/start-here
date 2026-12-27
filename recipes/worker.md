# Cloudflare Worker — direct entry (candidate)

- Result: authenticated registry with durable state and transaction/claim semantics. No Sheets or GitHub prerequisite for a new deployment or consumption of an existing compatible service.
- Choose install vs adopt. Adoption needs an authorized existing endpoint, compatible interface and scoped identity. New installation needs a qualified versioned deployable package, authorized cloud account, deployment route and storage binding. No package published by this kit yet.
- Plan: confirm service interface, provider limits/cost, isolated target, auth/scopes, secrets manager, backup store and rollback. Actual user grants apply; a manifest is not permission.
- Install: follow pinned package instructions when available; create isolated database, initialize schema and synthetic fixtures, configure authenticated front door (MCP or another qualified interface). Keep auth and account data private. No live migration by default.
- Adopt: probe exact service version, schema compatibility and identity server-side. Use existing service; do not create another database simply for adoption.
- Verify: authorized read/write/reopen, denied out-of-scope write, two competing claims with exactly one success, idempotent retry, handoff/decision history, actual independent backup/restore and fresh-session use. Confirm failed or unrun checks, not just HTTP health.
- Migration: export source, compare stable IDs and counts, pause source writer at approved cutover, verify new writer, preserve rollback. GitHub backup is optional; any qualified independent store can serve.
- Status: integration contract only. Package, gateway and live proof are not yet qualified. Do not present this route as installable today.
