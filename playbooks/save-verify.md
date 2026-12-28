# Save and verify

- Trigger: file/registry update, claim, publication, install, migration, finish.
- Inputs: intended exact change, destination, current revision, authorized writer, backup/rollback path.
- Output: durable receipt or explicit unsaved/unknown state.

## Before

- Confirm destination authority, visibility, target/account, permission, current state.
- Scope exact diff; preserve unrelated entries and history.
- Stage operation ID/revision; backup when effect warrants.
- No credential in content or logs; never use public template for private records.

## Apply and readback

1. Use designated writer or qualified guarded adapter.
2. Reopen actual destination at resulting version (not an echoed request or cached response).
3. Compare exact content/bytes/hash, affected IDs/status, dependencies, links, resulting behavior.
4. Receipt: operation/file/revision ID, expected vs actual, time, route, check and outcome.
5. Uncertain outcome → lookup stable ID/current revision; do not blind retry.
6. Missing write access → staged update with explicit unsaved status.
7. Failed readback → keep affected step open; preserve staged payload and verified work.

## Completion

- Verify saved state and applicable acceptance criteria; record residuals and next action.
- Do not claim verified from response status, screenshot, filename, size, or draft alone.
