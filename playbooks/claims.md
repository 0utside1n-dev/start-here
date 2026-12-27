# Shared work and claims

- Trigger: multiple sessions working on tasks or shared files.
- Identify task owner, dependencies and scope. Do not claim someone else's work or wait on unrelated tasks.
- With manual/files/Sheets records, use a single writer or explicit serialized allocation; no technical exclusivity guarantee. Resolve collisions before overlapping writes.
- With the [Git registry](../recipes/repo-registry.md), use a validated non-force canonical publication and verified claim ID/revision; trusted writers only. Do not merge independent SQLite snapshots.
- With a qualified service, check authenticated actor, atomic transition, idempotency, refusal and readback before relying on it. Handoff is not a claim or a grant.
