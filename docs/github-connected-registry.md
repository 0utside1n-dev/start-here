# Connected Git registry — trusted publisher 0.1

- This route is for a private repository with a connector capable of Git data operations and a local validator.
  - It does not require Sheets or a particular connector.
  - For ordinary Git with credentials already configured, use the CLI publisher in [tools](../tools/README.md).
  - Do not embed tokens in files or command arguments.

## Setup

- Choose a new authorized private repository, or inspect an existing private workspace.
  - Read repository owner, visibility, default branch, write scope, and current revision.
  - Refuse an unknown destination or public storage of private records.
- For a new repository, initialize an empty commit branch and generate the private folder using `workspace.py generate --route repo`.
  - Preserve existing content.
  - Use the Git-data sequence below to publish generated paths as one commit, then reopen each blob at the resulting revision and replay the new registry.
  - Do not overwrite populated work.
- A connector that only reads source, or only writes arbitrary paths via a Contents API, is not a concurrent registry publisher.
  - Use staged operations with one designated writer instead.
- Confirm actual tool availability; [Composio](../recipes/composio.md) is a recommended optional route alongside a native GitHub connection.
  - Do not assume a particular provider exposes these operations.

## Exact conditional publication

1. Read current branch commit H and its tree T.
   - Fetch the complete tree at T (reject truncated trees, missing blobs, symlinks or non-file entries in the registry).
   - Materialize the exact base and events in a fresh local scratch directory; verify each read blob SHA against the pinned tree.
   - Retain the previous observed revision and fingerprints.
   - Check ancestry and unchanged history on repeat reads.
2. Stage a portable operation outside tracked records. Run the read-only planner:

       python3 tools/registry.py connector-plan LOCAL_SNAPSHOT OPERATION_JSON --base-commit H --base-tree T

   - Substitute the actual 40-character Git object IDs.
  - The planner returns the observed history fingerprint, exact operation and only one new event tree entry.
  - It does not fetch, authenticate, write to the repository or prove that H/T are current.

3. If status is already_present, reopen the operation and verify exact payload; do not publish a duplicate. Otherwise:
   - Git data create tree, using T as base_tree and tree_entries exactly as returned.
   - Create commit with the new tree and **one parent H**. Verify parent and tree response.
   - Update the chosen existing branch to the new commit with force=false.
     - Never force-push, blindly rebase untouched event commits or use a normal PR merge to combine competing event chains.
4. Read the actual current branch even after an error or uncertain response.
   - Compare current ancestry and exact old fingerprints; stop if prior base or history changed.
   - Fetch complete new registry files, verified against the pinned tree, into a new directory.
5. Check the result by operation ID (save the plan JSON outside the published workspace):

       python3 tools/registry.py connector-verify FRESH_SNAPSHOT PLAN_JSON

   - If verified, retain the receipt and new HEAD.
  - If not_present after a proven changed head, review the original unchanged staged operation against the new validated state and generate a new plan; a stale same-task claim or revision is refused.
  - If readback is uncertain, do not try another writer or force retry.

## Why the condition matters

- GitHub's non-force ref update is fast-forward-only, not a general expected-head compare-and-swap.
  - With one new commit whose sole parent is the observed branch H, trusted no-rewrite publishers reject sibling commits after a competing write.
  - Forced ancestor resets, arbitrary merges or privileged bypasses undermine the assumption.
  - GitHub GraphQL has an expectedHeadOid primitive, but this package does not claim it is exposed or qualified for a particular connector.
- The local validator now also refuses changed historical base/event bytes and diverging observed heads.
  - Detecting changes since an observed checkpoint is not proof that all history before the first observation was honest.
- Git permissions identify a provider account, not separate assistant sessions using that account.
  - Actor and claim labels are not credentials.
  - Use the transactional Worker candidate if individually authenticated writers are needed; qualify the specific service before depending on it.

## Qualification evidence and recovery

- Connected synthetic trial: private initial scaffold, exact pinned blob reopening, competing sibling commits (stale update rejected and branch unchanged), revalidated independent operation appended successfully, same-ID repeat detected without a second write, changed payload under same ID refused, claim and completion handoff read back, SQLite view rebuilt, prior revision retained.
  - Write via Composio and pinned source read via native GitHub tools.
  - Separate local process replay was tested; genuinely separate provider identities, ordinary UI, branch-permission denial and cross-provider continuation remain unqualified. A separate synthetic branch also demonstrated native GitHub create, update and restore of a benign file with exact blob readback and unchanged registry history; this does not qualify the Contents API for concurrent registry publication.
- Restore an ordinary benign file with a new scoped commit when authorized. **Do not revert, delete or rewrite a registry event**: release or correct it through a new operation, or recover an old portable export into a distinct isolated workspace and explicitly choose authority after reconciliation.
- Store private backups and staged operations outside published public code; archive and verify selected revision before any migration or backend change.

- Official sources: [Git references](https://docs.github.com/en/rest/git/refs), [Git trees](https://docs.github.com/en/rest/git/trees), [Git commits](https://docs.github.com/en/rest/git/commits), [GraphQL commit mutations](https://docs.github.com/en/graphql/reference/commits).
