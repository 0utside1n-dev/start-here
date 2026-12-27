# Save and verify

- Trigger: any write, setup, migration or completion.
- Identify authoritative destination and expected change. Preserve previous revision/backup if material.
- Write only the authorized target. Reopen the actual destination, verify expected IDs/content and unchanged boundaries.
- Report expected/observed, tool and version, time, result, failure and next action. Unknown is not a pass.
- If uncertain, read current state before retrying; don't blindly append or duplicate a task. If no write or readback is available, produce a manual record and label it unsaved/unverified.
