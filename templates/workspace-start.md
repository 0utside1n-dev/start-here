# START HERE — private file workspace

- Authority: this workspace's current owner-approved rules + records.json.
- Installed operating kernel: `.start-here/START-HERE.md`.
- Applicable procedures: `.start-here/modules.json`; hash/version checked by the local session planner.
- Offline reference: `.start-here/catalog/index.md`; bundle content pin: `.start-here/bundle.json`.
- Local check: `python3 .start-here/workspace.py verify-bundle .start-here` (content integrity only).
- Profile: profile.json; observed capability, not action authority.
- Owner workspace overlay:
  - Purpose / outcome: confirm with owner.
  - Limits / access / budget: owner-approved current decisions.
  - Designated writer: one writer until enforced coordination verified.

## Start / work / finish

1. Read the installed kernel; reopen the current records.json and relevant decisions/handoff.
2. Run read-only session inspection if available: `python3 .start-here/workspace.py session records.json TASK_ID --actor SESSION_ID --index .start-here/modules.json --action session_start`.
3. Verify actual authority, ownership/dependencies, and context; no overlapping writes.
4. Work within scope; preserve all original asks; save and reopen exact changes.
5. Handoff / close: evidence, actual acceptance, unresolved work, next actor/trigger.
6. Change storage: validate export, restore and cutover; one authority.
- No tool → manually apply the same kernel and selected procedures; do not infer access.
