# Local helper (Python 3.10+)

- Run from the kit root. No network, credentials, dependencies, or external accounts are used.

- Inspect health: `python3 tools/workspace.py check`
- Plan a chosen route: `python3 tools/workspace.py plan registry.worker.adopt --action claim`
- Plan a private folder: `python3 tools/workspace.py generate --destination ./workspace-private --name "My workspace"`
- Apply folder creation only after reviewing plan: same command with `--apply`. New destination only; existing directory is refused to protect work.
- Inspect current task (read-only): `python3 tools/workspace.py session examples/event.json T-002 --actor session-two --action session_start`
  - Output: readiness/claim review candidate, dependency gaps, scoped decision pointers, relevant context, other ready tasks, applicable installed modules if index supplied.
  - No claim, authorization, current remote state or permission inferred.
- Generate copies: kernel, selected operational playbooks, task/evidence templates and SHA-256-pinned module index in .start-here.
  - From generated private folder use `python3 .start-here/workspace.py session records.json TASK_ID --actor SESSION_ID --index .start-here/modules.json` (Git route: pass a verified current export).
  - Changed applicable kernel/module → stop selection; reconcile source/version; no automatic overwrite.
- Verify portable records: `python3 tools/workspace.py verify ./workspace-private/records.json`
- Diagnose a saved profile: `python3 tools/workspace.py plan storage.files --profile ./workspace-private/profile.json --action save`
- Export/recover local data: copy the complete private folder to separate private storage; validate records before adopting.
  - If generation failed, inspect partial files and do not blindly retry.
  - Keep previous folders intact; no automated destructive removal.
- Maintainers: `python3 tools/workspace.py catalog --write` then `python3 tools/workspace.py check` and `python3 -m unittest discover -s tests`.

- Manual route: copy `START-HERE.md` alone or create files from `templates/`.
  - The helper is optional, not a provider installer.
  - Catalog status denotes package development; profile observations denote actual recorded checks, not permissions. The planner distinguishes historical verified receipts from action/target/version-matched receipts. Recheck actual current access.
  - External setup scripts will be added as routes are qualified.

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
