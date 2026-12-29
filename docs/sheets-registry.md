# Sheets registry — installer contract 0.1

## Choose this route

- Optional connected rung; no GitHub, SQLite or Composio requirement.
- Use a native Google Sheet in a private Drive folder.
  - Keep working rules, context and backups in that private folder or another explicitly chosen private store.
- Default: one designated writer, multiple readers.
  - Separate Google identities and restricted ranges can limit writers; sessions sharing one connector identity cannot be distinguished by Sheet permissions.
- Do not migrate a live registry, change permissions, or make a second authoritative writer during qualification.

## Setup checklist (agent or person)

1. Read [entry rules](../START-HERE.md), [recipe](../recipes/sheets.md), [connector route](../recipes/composio.md) and [portable records](records.md).
2. Select account and explicit private folder; confirm existing access and cost.
   - Create a new empty native Sheet.
   - Read Drive metadata (parent, sharing, permissions, current identity); stop if visibility is unknown or not intended.
3. Read fresh spreadsheet metadata and **the entire existing grid** of the single tab using FORMULA render or raw typed cells.
   - Save that as a JSON object keyed by tab name (empty tab: empty array).
   - Never shrink a nonempty workbook, and never use evaluated blank cells as proof of emptiness.
4. Plan the structure and inspect the returned native Sheets API request array.
   - Apply only to the verified new workbook using the connector's raw batchUpdate or approved local API client.
   - Verify seven exact tabs, dimensions and frozen header rows.
5. Read every new tab in FORMULA mode; confirm no entries.
   - Plan seed requests from the portable fixture or user's authorized export.
   - Apply once, then reopen.
   - Do not retry a partially applied seed or overwrite a populated workbook.
6. Read values in UNFORMATTED_VALUE mode, formulas in FORMULA mode, and typed grid data with `userEnteredValue`.
   - Preserve only private copies.
   - Check derived warnings, validation and account metadata separately.
7. Export; compare to the original input structurally.
   - Re-run verification in a fresh process.
   - For an actual workspace, reopen with a fresh session and demonstrate one real handoff before declaring adoption.

## Offline commands (shell optional)

- Python 3.10+ and standard library only.
  - All commands emit JSON; they do **not** contact Google or require credentials.
  - Use any connector that supports the required operation; use a native Sheets UI for the manual route.
  - Never paste credentials into the assistant or store them in generated files.

```sh
python3 tools/sheets_registry.py structure --capacity 100 --metadata new-sheet.json --snapshot blank.json
python3 tools/sheets_registry.py seed --capacity 100 --records examples/event.json --metadata layout.json --snapshot empty-tabs.json
python3 tools/sheets_registry.py export --capacity 100 --snapshot effective.json --formula-snapshot formulas.json --grid typed-grid.json
```

- Capacity: 10–500 data rows *per tab*, plus one header; choose at installation.
  - Growth requires a planned new workbook/export and restore or reviewed formula expansion, never silent truncation.
- Metadata: native spreadsheets.get result, containing sheets[].properties with title, sheetId and gridProperties.
  - The typed-grid read must contain one A1-origin fully bounded range per tab, gridProperties and data[].rowData[].values[].userEnteredValue.
- Snapshots: exact tab names as keys, arrays of row arrays as values.
  - Do not pad omitted trailing blanks with zeroes.
  - Formula snapshots include every generated derived cell.
  - Use the same requested ranges and single-writer freeze across the three reads.
- Data: typed string values, never formula evaluation for user content.
  - Only the installer generates formulas.
  - Strings beginning with equals remain text.
  - Context read_when arrays are JSON text with an explicit typed marker in extra_json; plain trigger strings remain strings. Status and supersedes retain their original types in extra_json.
  - New Tasks layout carries claim_id in column I, extra_json in column J. Older nine-column workbooks are supported for checked export only (claim ID retained in legacy extra_json). The original nine-column release also lacked the later four guidance rows; exact original metadata or the complete current guidance set is accepted for legacy export, not partially altered metadata; their old Ready column does not inspect claim ID and must not be considered current qualification.
  - For upgrade: freeze the existing writer, validate typed/formula/effective legacy export, back up, restore to a new workbook with the new layout, compare records and readiness, obtain separate cutover authorization. Keep the older workbook readable; do not overwrite headers or clear residual claims to make export pass.
- Any validation failure stops installation/export; retain the original snapshot and diagnose. Never promote an invalid export.
- Formula locale: the verified fixture used English US. For another locale, qualify the exact formulas and readback before use.
- Manual/no-shell: [manual setup](../templates/sheets-manual.md). A generated row plan and formula map help agents with connectors that lack structural batchUpdate.

- API operation reference: [batchUpdate](https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/batchUpdate), [spreadsheet get](https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/get), [values batchGet](https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets.values/batchGet), [Drive permissions](https://developers.google.com/workspace/drive/api/reference/rest/v3/permissions).

## Session workflow

- Read START HERE, private working rules and relevant Context index entries; read task by stable ID, never assume row coordinates persist.
- Check the current owner and dependency results; validate export before claim. A designated writer records session/owner and in_progress (and claim ID if using one), then reads back.
  - If another writer or changed record appears, stop this mutation and coordinate.
- Write only intended input cells after refreshing the row and verifying identity.
  - Preserve unknown metadata in extra_json; never overwrite formula columns.
  - Append handoff records; keep history and decisions.
- On completion: save evidence, set status and receipt, clear the owner/claim only as part of verified release, read back. Leave next work discoverable.
- On interrupted session: reopen the actual records; confirm active ownership or arrange deliberate release.
  - Never assume a stale timestamp alone transfers authority.
- For backup/restore: freeze writes, export and validate; save privately with date and checksums; restore into a fresh workbook; compare all collections, IDs, extra fields, dependencies and derived status; independently reopen.
  - Change the authoritative store only after separately authorized cutover.

## Guarantees and limits

- Ready depends on exact task IDs, complete prerequisites with receipts, no blocker, no owner and no claim ID (new layout).
  - Invalid/missing/duplicate dependencies for the task prevent readiness; cycles, orphan rows and duplicate IDs require the full export validator.
  - Ready is **not** an atomic claim or a full integrity validator.
- Formula ranges carry warning-only protections.
  - These discourage accidental edits; they do not enforce access.
  - To enforce using Sheets account identities, use the owner's UI to restrict named editors to appropriate ranges and test a distinct non-editor's denial in a disposable copy.
  - Don't widen sharing; no automatic permission changes.
- Do not run overlapping automatic writers against this route.
  - Different sessions using the same identity share the same capabilities.
  - For transactional exclusivity, use a proven Git conditional-publish route or transactional registry service.
- Verified synthetic trials: native creation through Composio, native batch setup, correct blocked/eligible/missing/duplicate prerequisite results, exact original-value restoration, typed export, separate private workbook restored from the export, and separate connector reopening with warning protections confirmed.
  - The original nine-column metadata-only workbook was subsequently exported read-only into a new ten-column layout; all portable records, typed cells, readiness checks and formulas verified. The connected fixture moved from blocked to ready after synthetic prerequisite completion, then to not-ready with a residual claim ID. All changed cells and formulas were restored to the exact target baseline; original source unchanged. The original fixture had a synthetic active-status row; the restored copy was inspection-only and no live claim or authority was transferred.
  - No actual-user migration, independent cross-model session, role-denial test or performance at maximum capacity was performed.
