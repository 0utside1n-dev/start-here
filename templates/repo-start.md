# START HERE — private Git registry

- Authority: selected private repository branch, registry/base.json + ordered immutable registry/events/.
- Installed kernel: `.start-here/START-HERE.md`; applicable procedures: `.start-here/modules.json`.
- Offline reference: `.start-here/catalog/index.md`; bundle content pin: `.start-here/bundle.json`.
- Local check: `python3 .start-here/workspace.py verify-bundle .start-here` (content integrity only).
- Profile: profile.json; observed capability, not authority.
- Owner workspace overlay: purpose, current limits and selected writer/role.

## Start / work / finish

1. Read installed kernel; reopen actual canonical branch and current replay:
   - `python3 .start-here/registry.py inspect .` or export.
   - `.start-here/docs/git-registry.md` and `.start-here/docs/github-connected-registry.md`: operation rules.
   - Session inspection: use a verified current portable export with `.start-here/workspace.py session`.
2. Confirm authority, dependencies, status, current claim and exact relevant decision.
3. Stage operation with stable ID; publish only through qualified non-force writer; verify claim before work.
4. Progress/release/complete: exact task revision + claim ID; reconcile competing write; never merge SQLite or old event chains.
5. Save/reopen; record receipt, unresolved gaps, next action; verify acceptance and actual required use.
6. No safe writer → staged proposed operation, not saved; preserve unchanged history.
7. Cutover: validated export, independent restore, freeze previous writer, one authority.
