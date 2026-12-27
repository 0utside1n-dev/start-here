# GitHub — optional route

- Result: versioned private working records, agent entry and optional [Git registry](repo-registry.md), not a requirement for manual files or Sheets.
- Prerequisites: account and authorized repo/branch; choose native connector, [Composio](composio.md), CLI or user-mediated browser route according to actual host. No account required for reading the public kit.
- Plan: distinguish public kit and private workspace. Verify visibility, owner and existing history. Create a private repository only if the person chooses it; no bulk private exports to public repos.
- Apply: add private START-HERE.md, AGENTS.md pointer, context and portable records, or adopt existing files without overwriting. Use scoped edits and safe branch workflow. Review work and checks before publication or merging as applicable.
- For concurrent registry writes: use the [Git event publisher](repo-registry.md), not arbitrary file edits, binary database merges or blind PR merges. Confirm the current head, validate exact staged operation, advance without force and read back. Never assume a read-only connector can publish.
- Verify: follow the [connected registry procedure](../docs/github-connected-registry.md) for exact tree/commit/ref publication, stale-write refusal, readback, and recovery. No inference of write access from read access.
- Recover: retain remote and offline exports; revert a scoped non-registry file change with a new commit; registry history uses semantic append corrections, never deletion or revert of event commits. Revoke connector if no longer needed.
- Status: connected synthetic Git-data publication qualified via Composio and pinned native GitHub reads. Native connector create, update, original-file restore and exact readback were tested on a separate synthetic branch without changing registry history. Native Contents API does not qualify as a concurrent registry publisher. Separate account/host identity and ordinary UI remain unqualified.
