# Google Drive / Sheets — connected registry

- Result: private native workbook and shared context folder. No GitHub requirement.
- Start: choose a single writer, private account and folder; verify actual access.
  - Use native Drive/Sheets connector, [Composio](composio.md), or the [manual route](../templates/sheets-manual.md).
  - No new account or paid service is mandatory for the other rungs.
- Install: follow the [installer contract](../docs/sheets-registry.md).
  - The local planner generates actual Sheets API requests, typed values, formula cells and warning-only derived protections.
  - It never contacts Google itself.
- Qualify: create a fictional workbook, check private destination, run dependency tests, export and restore to a second private workbook, reopen and verify.
  - Do not change an existing workbook's writer or migrate private records during testing.
- Work: use the portable question/task/decision/context rules; read task identifiers and current state, record ownership, save and reopen, append handoff.
  - Ready is advisory, not an atomic claim.
  - Enforce named Google identities separately if needed; shared identities cannot provide per-session writer restrictions.
- Upgrade: use a verified export/restore and explicit cutover to Git or a transactional Worker; never run both stores as active writers.
- Status: installer, export and restore locally and connector-tested with synthetic records.
  - Manual UI, independent cross-provider adoption, distinct-account denial and live migration are still unqualified.
