# START HERE — private Git registry

- Purpose: record the person's goal, scope and done-when before work.
- Authority: the selected private repository branch, `registry/base.json` plus ordered immutable `registry/events/`. Do not edit existing registry events or merge SQLite files. Exports and SQLite views are derived.
- Read the profile, current registry replay, task, relevant context and handoffs. Use the private workspace's copied helper: `python3 .start-here/registry.py inspect .`; `.start-here/git-registry.md` defines operations. Only registry.py is an installed entry point; workspace.py supplies shared validation. Use an authorized publisher for remote writes. Check the actual branch and permissions; an assistant's local cache is not current.
- Claim before overlapping work; only a verified published claim is effective. Use a stable session actor and operation ID; progress/release/complete need the current task revision and claim ID. Dependency changes and conflicting writes must be reconciled.
- Record links, receipts, decisions, findings and next steps; keep sensitive data private. Never treat a decision record as a grant or a self-reported actor as authenticated.
- Without a capable tool, prepare a staged JSON operation for the person or authorized publisher. Do not claim it landed. A single writer may append locally, then verify and publish before other sessions rely on it.
- To change storage, export and validate, back up, freeze the previous writer and verify the new route before activating it. Do not maintain two authorities.
