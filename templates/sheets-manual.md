# Manual Sheets setup — no connector required

- A blank private Google Sheet is sufficient.
  - First read [START HERE](../START-HERE.md) and keep it as the workspace working guide.
  - Choose one writer and never share real records publicly.
- If the assistant has a shell, run the optional planner.
  - Otherwise copy the headers below, use a simple small test with fictional tasks, and verify manually.
  - This manual route is not an automatic, schema-verified install unless all checks in the [installer contract](../docs/sheets-registry.md) succeed.

| Tab | Header columns in order |
|---|---|
| START HERE | key, value |
| Tasks | id, outcome, done_when, status, owner, receipt, blocker, next, claim_id, extra_json |
| Dependencies | task, prerequisite, check |
| Handoff log | id, task, time, actor, event, verified, evidence, open, next, authority, extra_json |
| Decisions | id, time, owner_words, scope, status, extra_json |
| Context index | id, path, purpose, read_when, version, extra_json |
| Ready | id, readiness |

- For the optional exact installer format, use `python3 tools/sheets_registry.py manual --records examples/event.json --capacity 100` to generate all input rows (including START HERE keys and extra_json); `python3 tools/sheets_registry.py formulas --capacity 100` generates explicit formula positions ("row,column", one-based).
- Start with 101 rows per tab, columns as listed, frozen first row.
  - For source cells use Plain text before entry; verify values including leading equals.
  - Never import untrusted strings as formulas.
  - Formula cells only use the following known formulas.
  - Add status dropdown for not_started, in_progress, blocked, done.
- Enter two synthetic tasks (based on [sample JSON](../examples/event.json)), second depending on first.
  - Record exact IDs.
  - If not using formulas, check readiness manually against all dependencies and receipts.
- For 100 data rows, paste each formula into the named cell, then fill down to row 101.
  - Other capacities require adjusting the anchored endpoint on every range.

- Dependencies C2:
```
=IF(AND(A2="",B2=""),"",IF(OR(A2="",B2="",EXACT(A2,B2),SUMPRODUCT(--EXACT(Tasks!$A$2:$A$101,A2))<>1,SUMPRODUCT(--EXACT(Tasks!$A$2:$A$101,B2))<>1,SUMPRODUCT(--EXACT(Dependencies!$A$2:$A$101,A2),--EXACT(Dependencies!$B$2:$B$101,B2))<>1),"invalid",IF(SUMPRODUCT(--EXACT(Tasks!$A$2:$A$101,B2),--EXACT(Tasks!$D$2:$D$101,"done"),--(Tasks!$F$2:$F$101<>""))=1,"done","waiting")))
```
- Ready A2:
```
=IF(Tasks!A2="","",Tasks!A2)
```
- Ready B2:
```
=IF(Tasks!A2="","",IF(OR(SUMPRODUCT(--EXACT(Tasks!$A$2:$A$101,Tasks!A2))<>1,Tasks!B2="",Tasks!C2=""),"invalid",IF(AND(EXACT(Tasks!D2,"not_started"),Tasks!E2="",Tasks!G2="",Tasks!I2="",SUMPRODUCT(--EXACT(Dependencies!$A$2:$A$101,Tasks!A2),--(Dependencies!$C$2:$C$101<>"done"))=0),"ready","not_ready")))
```

- Set warning protections on Dependencies C2:C101 and Ready A2:B101.
  - If you need real editor restrictions, choose named accounts intentionally and test with another account. A warning alone is not permission enforcement.
- Verify with fictional records: first task in_progress → second not_ready; first done with receipt and released owner → second ready; add missing/duplicate dependency → second not_ready.
  - Restore original input rows and verify again. A fresh session should reopen, inspect the right task and append one handoff, with the designated writer confirming the saved record.
- For a simple manual workspace, download a private workbook copy and keep a dated portable record; use the full typed/formula/effective export checks for qualified migration.
  - Do not call a manual copy an automatically verified migration.
