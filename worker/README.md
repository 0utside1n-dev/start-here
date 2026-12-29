# Private transactional registry Worker — source candidate 0.2

- A small, single-workspace D1-backed HTTP adapter for the portable records and operation format in [records](../docs/records.md) and [Git operation contract](../docs/git-registry.md).
  - The source and prebuilt package are supplied with bounded local and managed-runtime qualification evidence; see [Status](../STATUS.md).
  - It is not a currently deployed service, installed connector, qualified Cloudflare Access integration, MCP server, production assurance or permission grant.
  - It does not require Sheets or GitHub.

## Ready-to-deploy package

- [Download the versioned Worker package 0.2.1](https://github.com/0utside1n-dev/start-here/raw/3fa9eed4c5e15aa63fddc9965018e4ed6ca9cc21/worker/start-here-worker-0.2.1.zip) from the full repository release, or open `worker/package/README.md` when the Worker module is selected.
- The ZIP contains the exact dependency-free prebuilt Worker ES module, inactive configuration, D1 migration, instructions, license and hashes. It is a native Workers artifact, not a Docker container, and does not create resources or grant authority.
- Rebuild and verify from the source tree: `python3 worker/package.py --check`. The same HTTP acceptance tests exercise the source and packaged handler.
- In a minimal selected bundle, fetch the optional Worker module from the pinned public source rather than expecting the package files to be installed.

## Design

- Each database has a base event numbered zero and immutable subsequent events.
  - Each event stores one canonical operation and one successor portable snapshot.
  - An operation's task revision and exact claim ID are checked by the reducer; one guarded SQL INSERT checks the exact database sequence and unique operation ID before appending the new snapshot and receipt together.
  - There is no cross-request transaction, force overwrite, or last-writer-wins update.
- Concurrent writes from the same tip: at most one inserts.
  - The other caller rereads; if its own task is still eligible, it may submit the same staged operation again.
  - Identical committed operation retries return the original receipt, including after later operations.
  - Reusing an ID with different content is a conflict.
  - After an uncertain response, reread the specific operation ID rather than blindly retrying.
- All operations target one D1 database, one workspace.
  - Reads use the direct D1 primary binding, not replicas.
  - SQL triggers reject updates/deletes to history; administrators controlling the database remain trusted and can change its schema.
  - No active claim expiry or automatic takeover. Use normal release or exact audited recovery.
- Each event stores a full snapshot (bounded to 256 KiB UTF-8; operation bounded to 64 KiB).
  - This intentionally favors a simple atomic invariant over cost and storage efficiency.
  - It is for small workspaces and not a promise of scaling, real-time delivery or provider capacity.
  - Check current free limits and spending protections before any remote use; no cost assumptions.
- JSON extra fields survive ordinary operations.
  - The JavaScript reducer validates the shared schema (including task/dependency and append-only context lifecycle invariants) and operations; it is not claimed byte-identical to Python; malformed timestamp and duplicate-key parsing can differ.
  - Only send validated, unambiguous portable JSON.
  - Canonical identity uses sorted object keys and parsed JSON values, with a bounded nesting depth and safe integer range.
  - Initial import rejects active claims; resolve them at the previous authority.
  - It supplies missing revision/empty claim fields and removes the Git backend authority marker while keeping portable records.
- Distinct high-entropy bearer credentials hash to configured distinct identities.
  - All configured identities read all workspace records, **not per-task data isolation**.
  - The reader role cannot write; worker role can claim/progress/complete/block/release only its configured task IDs (or explicit all-task scope) and only its own active claim.
  - Admin can also initialize, create tasks, edit dependencies, unblock, append decisions/context, execute a specifically authorized recover_claim, and operate its own claims.
  - Recovery requires an adopted task-scoped decision binding the exact prior holder, claim ID, revision and authenticated recovery actor; worker/reader roles cannot perform it. It releases the claim, retains history and invalidates stale claim writes; it does not revoke the old actor credential. See the [recovery contract](../docs/git-registry.md#audited-lost-claim-recovery).
  - Server enforces actor equality; caller-supplied roles are ignored.
  - This does not prove that words attributed to an owner are actually authorized; admin remains responsible for recording authority accurately.
  - No credential issuance, delegated role creation, CORS, external contacts, messaging or wake action.
  - Approval requests and authenticated owner decisions need a separately qualified interface; recording a decision is not proof of consent to an external action.

## Qualification first: offline, no installs

- Use an existing Node runtime supporting standard Fetch API and Web Crypto (Node 20+ recommended) and Python 3.10+ with bundled SQLite.
  - From repository root:

    node --test worker/test.mjs
    python3 -m unittest discover -s tests -p test_worker_sql.py -v

- The Node harness tests reducer and HTTP route policy against a small D1-shaped adapter and, when Node provides node:sqlite, an actual local SQLite database using the exact migration and SQL.
  - Python tests exercise separate real-SQLite connections for CAS and backup/restore.
  - Neither is a Cloudflare runtime or production D1 proof.
  - Node tests substitute native Node timingSafeEqual for the Cloudflare Web Crypto extension; the Worker fails closed if the extension is absent.
  - Both test suites use only synthetic records and credentials.

## Local runtime and isolated remote installation

- Use only an already-authorized tool and version (no automatic npm install); verify its current documentation and target.
  - For a new project, consult the [Cloudflare CLI guidance](https://developers.cloudflare.com/cf/agents/index.md) and choose the current supported CLI.
  - If you already use Wrangler, the inactive example is a starting point; it does not activate any account or route.
  - Copy the example configuration into an ignored private file in this directory only after selecting the target.
  - Replace the placeholder database name/ID with your own isolated database.
  - The example disables public workers.dev and preview URLs; configure an explicitly authorized HTTPS front door only after reviewing access policy.
  - Do not enable a production or public endpoint merely to make testing convenient.

- Configure REGISTRY_ACTORS in the platform's secret manager, or for isolated local development in an ignored .dev.vars file.
  - Its value is a JSON array of objects with actor, role, token_sha256 (64 lowercase hex characters of SHA-256 over a random base64url bearer string of at least 32 random bytes), and tasks (worker role only; array of exact IDs or explicit "*").
  - Use unique actor names and secret digests.
  - Store the actual bearer only in the caller's authorized private secret store; never paste either credentials or digests into the repo, chat, query URL, profile or log.
  - Rotate/remove an actor digest to revoke, then verify denial; synthetic identity removal was verified in the isolated managed test. Independent recipient identities and production rotation remain separate.
- With selected private configuration and installed Wrangler, from this directory: wrangler d1 migrations apply DB --local --config wrangler.jsonc, then wrangler dev --local --config wrangler.jsonc.
  - Keep tests on a fresh isolated local database.
  - Explicit --local matters; remote commands are not substitutes.
  - Local runtime qualification still requires running the actual Wrangler/D1 emulator, not just these offline tests.
- Remote creation/migration/deploy is a separate, authorized action.
  - Verified managed installation order: create isolated D1, migrate/read back, create the Worker from the exact prebuilt module with no secret (fails closed), ensure public/preview routing is disabled, configure D1 and disabled observability, provision the actor digest secret, verify retained bindings and observability, then enable only the authorized bearer-protected test route. When any binding update changes the secret configuration, re-provision and verify the secret before routing. The packager does not automate account actions; Wrangler syntax still needs recipient verification.
  - Verify exact account, private database ID, current free allowance/spending protection, deployment route, secret configuration, private gateway, backups, and current Wrangler flags before acting.
  - No command here automatically creates a database or deploys.
  - Do not attach a live existing D1 store to this code unless that adoption/migration is explicitly selected and tested.
- Acceptance: authenticate distinct writer, other writer and reader.
  - Initialize synthetic portable export, read back, stage competing claims and require exactly one success; check same-ID retry and changed-payload rejection; stale revision, wrong claimant, wrong actor, denied role/task, revoked credential, dependency checks, persisted handoff and decisions.
  - Reopen in a fresh session.
  - Run backup/restore on a second isolated database, compare event receipts and portable state, then verify the reconstructed state.
  - Save separate local emulator, remote test, fresh-session, and permission-denial receipts.
  - Do not call unrun checks passing.

## Interface

- All requests use HTTPS (loopback HTTP only for local tests) and an Authorization bearer header kept in the user's authorized secret holder.
  - No credentials in query strings.
  - POST requests use application/json.
  - No browser CORS API.
  - Example observability is disabled until authorization headers, private request content, traces and log retention have been qualified.

| Method / path | Result |
|---|---|
| GET /v1/capabilities | Interface 0.2 / schema 0.1, authenticated actor, role, write scope, explicit candidate flag |
| POST /v1/initialize | Admin only; portable state body, one base event, exact retry only; no active claims |
| GET /v1/export | Current sequence and portable state; extract state for file/Sheets/Git export |
| POST /v1/operations | One operation using existing op_id/actor/time/kind/task/expected_revision/claim_id/data shape |
| GET /v1/operation?id=OP-ID | Committed operation receipt, or 404; reread after unknown response |
| GET /v1/event?sequence=0 | One immutable historical operation and portable snapshot; sequence zero is the base |

- 201 = newly committed, 200 = verified existing result, 400 = invalid body/operation, 401 = missing/invalid identity, 403 = denied role/scope, 404 = no such immutable event/operation, 409 = conflict (refresh and revalidate), 413 = bounds, 415 = non-JSON request, 503 = unavailable/unknown result (check by operation ID).
  - The HTTP client should not infer a write from a health response.

## Backup, restore and cutover

- Keep independent backups in an explicitly selected private store.
  - Record the sequence from GET /v1/export; then fetch each immutable event from zero through precisely that sequence, verify contiguous sequence/operation IDs and reconstruct state from base and operation history.
  - Compare the final portable state.
  - Save an array of returned events and the fixed-sequence export privately, then run `node worker/verify-history.mjs events.json export.json` from the kit root.
  - It replays every operation, validates each stored successor and compares the final export without modifying anything.
  - Do not include bearer secrets or verifiers in backup content.
- For full-fidelity history recovery, use the provider's supported D1 SQL export/import on an isolated second database and verify counts, exact operations and state at the same fixed sequence.
  - SQL migration and restore are not demonstrated by this module's offline tests.
  - Treat any mismatch as a failed restore.
  - Restore secret configuration through the secret manager separately.
- A portable state-only import creates a new base event and does not retain old event receipts; archive the verified original history and record the seam explicitly.
  - Freeze previous writers and release active claims before a separately authorized cutover.
  - One authoritative writer only.
  - Retain rollback to the former authority only while the target has not advanced and the former source is unchanged. Otherwise rehearse a reverse migration from the latest target. Never run both systems as writers.
  - The common offline migration plan and verification are described in the [recovery playbook](../playbooks/recovery.md). They compare supplied records and archive bytes, not real host access or freeze state.

## Official references

- D1 SQLite transaction and conditional write support: https://developers.cloudflare.com/d1/sql-api/sql-statements/
- Primary query consistency and prepared statements: https://developers.cloudflare.com/d1/worker-api/d1-database/
- D1 idempotent inserts/triggers: https://developers.cloudflare.com/d1/best-practices/retry-queries/
- Local development: https://developers.cloudflare.com/d1/best-practices/local-development/
- D1 export/import: https://developers.cloudflare.com/d1/best-practices/import-export-data/
- Platform limits: https://developers.cloudflare.com/d1/platform/limits/
- Wrangler bindings/configuration: https://developers.cloudflare.com/workers/wrangler/configuration/
- Secrets/configuration: https://developers.cloudflare.com/workers/configuration/environment-variables/

- Web Crypto constant-time digest comparison: https://developers.cloudflare.com/workers/examples/protect-against-timing-attacks/

- Current docs consulted when preparing this candidate; all live provider and deployment behavior remains to be qualified.
