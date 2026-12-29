# Local helper (Python 3.10+)

- Run from the kit root. No network, credentials, dependencies, or external accounts are used.

- Inspect health: `python3 tools/workspace.py check`
- Plan a chosen route: `python3 tools/workspace.py plan registry.worker.adopt --action claim`
- Plan a private folder: `python3 tools/workspace.py generate --destination ./workspace-private --name "My workspace"`
- Apply folder creation only after reviewing plan: same command with `--apply`. New destination only; existing directory is refused to protect work.
- Inspect current task (read-only): `python3 tools/workspace.py session examples/event.json T-002 --actor session-two --action session_start`
  - Output: readiness/claim review candidate, dependency gaps, scoped decision pointers, relevant context, other ready tasks, applicable installed modules if index supplied.
  - No claim, authorization, current remote state or permission inferred.
- Generate a locally navigable reference in `.start-here`: full documentation/catalog and selected executable payloads, plus a content-addressed source and bundle manifest. All links within the reference work offline.
  - Optional repeatable `--select CAPABILITY_ID` includes that capability and its true dependencies. For example `--select registry.worker.install` includes local Worker source, not a deployment or a configured service. Direct adoption does not need the deployment payload.
  - `python3 .start-here/workspace.py verify-bundle .start-here --expected-revision PIN_FROM_GENERATION` compares bytes and a previously recorded pin. Omit the expected pin for consistency only. The content snapshot identifies copied source bytes, not a claim about a Git commit or source authenticity.
  - Documentation is included for discovery even when its executable payload is not selected. Run commands documented relative to the kit root from `.start-here`; use absolute paths for private data or run the compatibility entry from the private workspace. Never put private records in the reference bundle.
  - The selected capabilities do not change authoritative storage or create operation receipts. Existing folders are not overwritten; no incremental upgrade or remote setup is implied.
  - From generated private folder use `python3 .start-here/workspace.py session records.json TASK_ID --actor SESSION_ID --index .start-here/modules.json` (Git route: pass a verified current export).
  - A full installed bundle is verified before selecting procedures. Changed bundle source/index → stop selection; reconcile source/version; no automatic overwrite. Legacy index-only folders still check their kernel and applicable module pins, but do not have full-bundle integrity.
- Verify portable records: `python3 tools/workspace.py verify ./workspace-private/records.json`
- Diagnose a saved profile: `python3 tools/workspace.py plan storage.files --profile ./workspace-private/profile.json --action save`
- Export/recover local data: copy the complete private folder to separate private storage; validate records before adopting.
  - If generation failed, inspect partial files and do not blindly retry.
  - Keep previous folders intact; no automated destructive removal.
- Maintainers: `python3 tools/workspace.py catalog --write` then `python3 tools/workspace.py check` and `python3 -m unittest discover -s tests`.

- Manual route: copy `START-HERE.md` alone or create files from `templates/`.
  - The helper is optional, not a provider installer.
  - Catalog status denotes package development; profile observations denote actual recorded checks, not permissions. The planner distinguishes historical receipts from current-context-scoped recorded effects. Recheck actual current access.
  - Supply a **separately observed current** mapping with `--operation-context PRIVATE_CURRENT_CONTEXT.json`. For each capability include `host`, `account` (stable redacted identity), `target`, `route`, `scope` as nonempty exact labels. Do not copy them blindly from an old receipt. The same alias under a changed account is not a match.
  - A `verified` observation's `receipt` object contains these five fields plus `id`, `capability_version`, `actions` (list of exact tested actions), `checked_at`, `expires_at` (timezone-aware ISO timestamps), `expected`, `actual`, `result: "pass"`. Choose validity appropriate to the actual check; no credential material. Historical string receipts are retained for traceability but never qualify a current operation. Missing, mismatched, expired, revoked or future-dated evidence does not qualify; keep the simpler route or recheck the actual operation. This is effect matching, not live authorization.
  - External setup scripts will be added as routes are qualified.

## One entry resolver

- No setup: `python3 tools/workspace.py entry --goal "Draft a checklist" --host "ordinary chat"`
  - Returns the smallest route and next action, not an account requirement, permission or automatic task claim. In an actual ordinary chat use the standalone kernel directly; Python is optional.
- Existing workspace: `python3 tools/workspace.py entry --goal "Continue the task" --host HOST_LABEL --profile PRIVATE_PROFILE.json --records CURRENT_EXPORT.json --task TASK_ID --actor SESSION_LABEL`
  - Select only the declared store and true dependencies; unrelated selected capabilities are listed but not treated as installed or mandatory. The snapshot is not live authority. If profile or record is absent/mismatched, identify or reopen the source rather than starting a duplicate master.
  - Add the actual separately observed `--operation-context PRIVATE_CURRENT_CONTEXT.json` and installed `--index PRIVATE_MODULE_INDEX.json` when available. The full supplied installed bundle is integrity-checked before its applicable modules are narrowed to the selected route; differing module versions are reported separately. Current host labels must match; missing/revoked/stale or changed scopes are unqualified, and the manual fallback remains an unsaved proposal when current authority cannot be reached.
- Direct advanced route: add `--target registry.worker.install --action install` only when that is the selected outcome; for an existing declared Worker default is adoption, not deployment. A different explicit target is a candidate route; no switch, installation, connection or authorization takes place.
- Choose the actual task from its goal/readiness and verify the current source before making consequential writes. The resolver never claims or decides owner scope.

## Optional repository registry

- Generated folders are new private workspaces, not the public kit.
  - Use the same Python helper with `generate --route repo --destination ./workspace-private --name "My workspace" --apply` only after selecting the destination.
  - The generated private branch contains base records, events, and version-matched registry helper/contract in `.start-here/`, not a SQLite DB.
  - In the generated workspace itself, use `python3 .start-here/registry.py inspect .` or the same helper with other registry commands.
  - Initialize/host Git only if the person chooses it; confirm private destination and branch before any push.

- Inspect: `python3 tools/registry.py inspect ./workspace-private`
- Preview one staged operation: `python3 tools/registry.py append ./workspace-private examples/operation.json`
- Single local writer only: same command with `--apply`; readback is checked. Do not append locally on concurrent remote clones and push blindly.
- Remote via trusted Git publisher: `python3 tools/registry.py publish PRIVATE_REMOTE main STAGED_OPERATION_JSON --private-confirmed`.
  - Replace placeholders with the authorized private remote and externally staged file.
  - Requires Git with an already authorized credential route and configured commit identity.
  - The flag confirms human-verified destination privacy; Git alone does not establish remote visibility.
  - Never embed credentials in the URL.
  - Publication is non-force, validates and retries only against the latest state, and verifies readback.
  - Keep your staged operation until confirmed.
  - Optional cross-session protection: use `--anchor-out NEW_PRIVATE_RECEIPT.json` on a verified publication, then `--anchor PREVIOUS_PRIVATE_RECEIPT.json --anchor-out NEW_PRIVATE_RECEIPT.json` on a later one. Keep prior receipts outside the published repository; inspect remote-effect and anchor-save results separately. See the [history anchor contract](../docs/git-registry.md#optional-cross-session-history-anchor-local-git-publisher).
- Export: `python3 tools/registry.py export ./workspace-private`; retain output in an approved private place.
- Query: `python3 tools/registry.py sqlite ./workspace-private ./registry-view.sqlite`; creates a new disposable database and verifies its contents.
  - Existing path refused; choose a fresh path for rebuild.
- Manual: pass a staged operation and current export to the designated publisher.
  - No connector is assumed.
  - See [contract](../docs/git-registry.md) and [recipe](../recipes/repo-registry.md).

## Optional Sheets registry

- Use the [Sheets installer contract](../docs/sheets-registry.md) for the offline request planner, typed-grid and formula readback, portable export/restore, and manual fallback.
  - No credentials or network access are needed by the local planner.

- For a trusted Git-data connector, the read-only `connector-plan` and `connector-verify` subcommands emit/verify an exact one-event publication plan against a pinned local materialization.
  - See [connected procedure](../docs/github-connected-registry.md).
  - No credential or endpoint is stored.

## Worker source candidate

- Run `node --test worker/test.mjs` and the Python unit suite to qualify the local reducer, SQLite SQL, and HTTP policy.
  - See [Worker candidate](../worker/README.md).
  - Remote installation and permission tests are separate.


## Offline migration rehearsal

Use exact privately observed source/target references and revisions; the example placeholders are not live destinations. Keep output and archives in private storage, not in the kit or a public repository.

- Prepare: `python3 tools/workspace.py migration-plan SOURCE_EXPORT.json SOURCE_ARCHIVE.zip --source-backend git --source-ref SOURCE_REF --source-revision SOURCE_TIP --target-backend worker --target-ref ISOLATED_TARGET_REF`
- Store the plan privately. Its target_records is the candidate for a new isolated backend; use the native importer, then independently read it back. Separately restore the source archive and export the restored source.
- Compare: `python3 tools/workspace.py migration-verify PLAN.json CURRENT_SOURCE.json RESTORED_SOURCE.json SOURCE_ARCHIVE.zip TARGET_EXPORT.json --source-ref SOURCE_REF --source-revision CURRENT_SOURCE_TIP --target-ref ISOLATED_TARGET_REF --target-import-revision IMPORT_TIP --target-revision CURRENT_TARGET_TIP`
- Use the actually observed current revisions, not blindly the old plan labels. Both commands are read-only and refuse active claims, changed source/target, archive mismatch or changed candidate data. The comparison does not prove independent restore provenance, permissions or writer freeze. Confirm these separately; see the [recovery playbook](../playbooks/recovery.md).
- For rollback, a changed target revision is refused even if its export matches. If target work advanced, preserve it and prepare a fresh reverse migration instead. No automatic switch, restore or credential change.
