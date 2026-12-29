# Repository-native registry — no Sheets or Drive required

- Result: one private Git workspace, portable records and optional SQLite query view.
- Status: local helper and connected synthetic GitHub qualification.
  - Separate provider identity, ordinary chat publication and cross-provider continuity remain unverified.
- Choose: local single writer, trusted Git publisher, or manual staged operations. A real shared writer needs Git (or an API capable of equivalent conditional publication); SQLite and Composio are optional.
- Authority: one chosen private branch. `registry/base.json` is the initial export; the ordered event files are append-only.
  - Never copy or merge a live database file.
  - SQLite is disposable.
  - Do not separately edit its data or an exported JSON view.
- Setup: use the [local helper](../tools/README.md) to create a new folder with the repository route.
  - Verify the generated files.
  - The private folder includes the version-matched registry helper, validator and contract; new sessions can use these without returning to the public kit.
  - With consent, initialize Git and commit the empty scaffold, then create/choose a private remote and publish the initial branch.
  - Confirm visibility, branch and access on the provider.
  - Do not use or fork the public kit as a workspace containing private records.
- No GitHub account?
  - Keep the folder local; one designated writer appends operations and transfers a verified export or backup. A Git host is needed only for remote shared publication.

## Session procedure

1. Read the private entry and profile.
   - Fetch the current canonical branch and replay the records.
   - Read the task, dependencies, relevant decisions/context and last handoffs.
2. Stage one JSON operation outside the tracked tree.
   - Use [the example](../examples/operation.json) and [operation contract](../docs/git-registry.md).
   - Set a stable unique operation ID.
   - Optional concern: use the version-matched [progress specimen](../examples/concern-progress.json); never add it on an older writer.
   - Use the actual task revision and claim ID; a claim is effective only after successful publication/readback.
   - Do not do overlapping work on an unverified claim.
3. Preview against current records; publish through the helper or a trusted authorized equivalent. A publisher fetches canonical HEAD, validates and builds a commit on that exact head, then attempts a non-force ref update.
   - If the branch advances, re-read and validate, never force-push or silently overwrite.
4. Reopen the current branch and verify the exact operation.
   - If the result is uncertain, retain the staged operation unchanged.
   - Retry with the same ID only after checking whether it landed.
   - Two distinct tasks may proceed independently. A stale same-task change must be reconciled.
5. Save durable findings, documents and evidence in private workspace paths and link them from the handoff.
   - Publish evidence before claiming it exists.
   - Large or sensitive data may belong outside Git, with a scoped reference; removing a file doesn't delete prior Git history.
6. Rebuild SQLite when needed from a fresh checked-out branch or export compact JSON for an ordinary chat. A chat without execution or binary access can prepare an operation for the person or an authorized publisher; it may not claim to have written or claimed the task.
   - No automatic connector setup is required.

## Boundaries and migration

- Git rejects a stale non-force update; the helper checks task revisions, claim IDs, dependency graph, completed prerequisites, event sequence and duplicate operation IDs.
  - The publisher additionally checks observed ancestor history and exact historical prefix.
  - These checks are voluntary in this trusted-writer model.
  - An account with arbitrary write access can bypass them; self-reported actor labels are not authenticated identities.
  - Do not rely on this as a security boundary.
- Never enforce concurrency by merely creating separate event files via a contents API or by blind rebases/merges.
  - Two conflicting events must not both be admitted.
  - No ordinary PR merge of independently prepared registry events is supported unless a trusted publisher revalidates and publishes a single exact new commit.
- Use the [connected Git-data procedure](../docs/github-connected-registry.md) and [GitHub route](github.md) for native tools, [Composio](composio.md) for discovered authorized tools, or the CLI helper.
  - If a connector has no suitable Git-data ref action or cannot run validation, use a manual staging handoff.
  - Keep one publisher; never try an alternative after an uncertain write before checking the target.
- Upgrade to [Sheets](sheets.md) for spreadsheet views and collaboration, or [Worker](worker.md) for enforced transactional admission and permissions.
  - Export to another private location, validate IDs/references and counts, resolve claims, freeze the old writer, test import and recovery, and explicitly choose the new authority.
  - Validated Sheets seeding and Worker base initialization are supplied; automated live cutover is not qualified.
