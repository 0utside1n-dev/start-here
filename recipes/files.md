# Files and projects — local/manual route

- Result: private durable record and thin provider entry pointer, no mandatory connector.
- Prerequisites: a file destination the person can retrieve; optional host file access or Python for local generator.
- Plan: choose private workspace name/path; inspect existing records.
  - Manual: copy START-HERE.md and the record tables into a master file.
  - Local helper: see `tools/README.md` for plan and generate; generation refuses existing destinations. For an existing pinned folder, use [staged upgrade and rollback](../tools/README.md#existing-workspace-inspect-stage-activate-and-roll-back).
- Native project/library: attach or save only if your host has that feature and the actual account allows it.
  - Put a short pointer in the project instruction if supported.
  - Never assume cross-provider access.
- Verify: reopen the exact saved record, then a fresh session retrieves current state, decision and next action.
  - If no direct write access, the person saves the update and confirms the revision.
- Recovery: export a portable copy; if switching hosts, give the same current record and check readback.
  - Keep the old master until the new one is verified.

- Host-specific adapters: [Provider setup](providers.md); use the [first handoff exercise](../examples/first-handoff.md) without a connector.
