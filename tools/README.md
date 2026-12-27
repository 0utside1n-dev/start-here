# Local helper (Python 3.10+)

Run from the kit root. No network, credentials, dependencies, or external accounts are used.

- Inspect health: `python3 tools/workspace.py check`
- Plan a chosen route: `python3 tools/workspace.py plan registry.worker.adopt --action claim`
- Plan a private folder: `python3 tools/workspace.py generate --destination ./workspace-private --name "My workspace"`
- Apply folder creation only after reviewing plan: same command with `--apply`. New destination only; existing directory is refused to protect work.
- Verify portable records: `python3 tools/workspace.py verify ./workspace-private/records.json`
- Diagnose a saved profile: `python3 tools/workspace.py plan storage.files --profile ./workspace-private/profile.json --action save`
- Export/recover local data: copy the complete private folder to separate private storage; validate records before adopting. If generation failed, inspect partial files and do not blindly retry. Keep previous folders intact; no automated destructive removal.
- Maintainers: `python3 tools/workspace.py catalog --write` then `python3 tools/workspace.py check` and `python3 -m unittest discover -s tests`.

Manual route: copy `START-HERE.md` alone or create files from `templates/`. The helper is optional, not a provider installer. Catalog status denotes package development; profile observations denote the user's actual checks, not permission. External setup scripts will be added as routes are qualified.
