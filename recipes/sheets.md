# Google Drive / Sheets — candidate route

- Result: private native workbook and shared context folder. No GitHub requirement.
- Prerequisites: account and explicit target; either suitable connector with read/write or user-mediated Sheets UI/import. Confirm cost and permission. Start with synthetic data, not live migration.
- Connection: user selects provider auth and private folder; verify read and scoped write against a disposable sample. Check actual account/target before creation. No secret in chat.
- Mapping: create START HERE, Tasks (ID/outcome/done-when/status/owner/blocker/receipt/next), Dependencies (task/dependency), Handoffs (ID/task/time/actor/event/evidence/open/next/authority), Decisions (ID/time/owner words/scope/status), Context (ID/path/use/trigger/version), derived Ready (read-only). Stable IDs independent of rows.
- Ready logic: not_started AND every dependency done AND no blocker; missing dependency is not ready. Do not write formulas' output cells. Keep one writer until exclusive claims are proven elsewhere.
- Apply: use verified native tools or manual UI, write synthetic data from `examples/event.json`, reload cells, inspect formula outcomes and duplicate-ID rejection procedure. Export JSON/CSV and verify counts and reference integrity. Test restore in an isolated copy before switching authority.
- Status: detailed native template/generator and real Sheets write/readback, formula and fresh-session trials pending. Do not declare installed from this outline alone.

- Optional connected route: choose the native Google Drive and/or Sheets connector, [Composio](composio.md), or manual import/export according to the actual host. The [repository-native registry](repo-registry.md) is independently adoptable; no Sheets/Drive account is a prerequisite for it.
