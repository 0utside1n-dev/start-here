#!/usr/bin/env python3
"""Offline Sheets API request planner and portable snapshot verifier. No credentials or network."""
import argparse
import json
import sys
from pathlib import Path
from workspace import verify_records

COLLECTIONS = {
    "Tasks": ("tasks", "id outcome done_when status owner receipt blocker next claim_id".split()),
    "Handoff log": ("handoffs", "id task time actor event verified evidence open next authority".split()),
    "Decisions": ("decisions", "id time owner_words scope status".split()),
    "Context index": ("context", "id path purpose read_when version".split()),
}
HEADERS = {"START HERE": ["key", "value"], "Tasks": COLLECTIONS["Tasks"][1]+["extra_json"],
           "Dependencies": ["task", "prerequisite", "check"],
           **{k: v[1]+["extra_json"] for k,v in COLLECTIONS.items() if k!="Tasks"},
           "Ready": ["id", "readiness"]}
LEGACY_TASK_FIELDS = COLLECTIONS["Tasks"][1][:-1]
LEGACY_HEADERS = {**HEADERS, "Tasks": LEGACY_TASK_FIELDS+["extra_json"]}
DERIVED = {"Dependencies": 2, "Ready": 0}
ENTRY = {
    "session_start": "Read the current private working rules and Context index; confirm the task and authority.",
    "single_writer": "One designated writer at a time. Ready is advisory, not an atomic claim.",
    "save_and_handoff": "Reopen saved changes; append evidence, open work, next action and scope to Handoff log.",
    "context_and_backup": "Keep private context and exports in the chosen private folder. Validate before migration.",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)

def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))

def check_capacity(capacity):
    require(type(capacity) is int and 10 <= capacity <= 500, "Capacity must be 10–500 data rows")

def source_rows(records, capacity):
    check_capacity(capacity)
    verify_records(records)
    rows = {k: [v[:]] for k,v in HEADERS.items()}
    known = {"schema_version","workspace",*(v[0] for v in COLLECTIONS.values())}
    rows["START HERE"] += [["schema_version","0.1"],["workspace",records["workspace"]],
                          ["capacity",str(capacity)],["extra_json",encode({k:v for k,v in records.items() if k not in known})]] + [[k,v] for k,v in ENTRY.items()]
    require(isinstance(records["workspace"], str) and records["workspace"].strip(), "Workspace must be named")
    for tab,(key,fields) in COLLECTIONS.items():
        for row in records[key]:
            extras = {k:v for k,v in row.items() if k not in fields and not (key=="tasks" and k=="depends_on")}
            absent = [k for k in fields if k not in row]
            values = [row.get(k,"") for k in fields]
            typed = {}
            if key == "context" and isinstance(row.get("read_when"),list):
                values[fields.index("read_when")] = encode(row["read_when"])
                typed["read_when"] = "array"
            require(all(isinstance(v,str) for v in values), f"{tab}: source values must be text")
            meta = {"extra":extras,"absent":absent}
            if typed: meta["typed"] = typed
            rows[tab].append(values+[encode(meta)])
            if key=="tasks":
                deps = row["depends_on"]
                require(len(deps)==len(set(deps)), "Duplicate dependency")
                require(not (row["status"]=="not_started" and row.get("owner")), "Unstarted task has an owner")
                rows["Dependencies"] += [[row["id"],d,""] for d in deps]
    require(all(len(v)<=capacity+1 for v in rows.values()), "Capacity exceeded; do not truncate")
    return rows

def formulas(capacity, legacy=False):
    check_capacity(capacity)
    n = capacity+1
    a=f"Tasks!$A$2:$A${n}"
    d=f"Tasks!$D$2:$D${n}"
    f=f"Tasks!$F$2:$F${n}"
    da=f"Dependencies!$A$2:$A${n}"
    db=f"Dependencies!$B$2:$B${n}"
    dc=f"Dependencies!$C$2:$C${n}"
    out={"Dependencies":{},"Ready":{}}
    for r in range(2,n+1):
        # EXACT treats case and wildcard characters literally.
        out["Dependencies"][(r,3)] = (
            f'=IF(AND(A{r}="",B{r}=""),"",IF(OR(A{r}="",B{r}="",EXACT(A{r},B{r}),'
            f'SUMPRODUCT(--EXACT({a},A{r}))<>1,SUMPRODUCT(--EXACT({a},B{r}))<>1,'
            f'SUMPRODUCT(--EXACT({da},A{r}),--EXACT({db},B{r}))<>1),"invalid",'
            f'IF(SUMPRODUCT(--EXACT({a},B{r}),--EXACT({d},"done"),--({f}<>""))=1,"done","waiting")))')
        out["Ready"][(r,1)]=f'=IF(Tasks!A{r}="","",Tasks!A{r})'
        out["Ready"][(r,2)]=(f'=IF(Tasks!A{r}="","",IF(OR(SUMPRODUCT(--EXACT({a},Tasks!A{r}))<>1,'
            f'Tasks!B{r}="",Tasks!C{r}=""),"invalid",IF(AND(EXACT(Tasks!D{r},"not_started"),'
            f'Tasks!E{r}="",Tasks!G{r}="",' + ("" if legacy else f'Tasks!I{r}="",') +
            f'SUMPRODUCT(--EXACT({da},Tasks!A{r}),--({dc}<>"done"))=0),'
            f'"ready","not_ready")))')
    return out

def props(metadata):
    return {s["properties"]["title"]:s["properties"] for s in metadata["sheets"]}

def check_layout(metadata, capacity, headers=HEADERS):
    check_capacity(capacity)
    p=props(metadata)
    require(set(p)==set(headers), "Unexpected tabs; preserve workbook and inspect")
    for title,fields in headers.items():
        grid=p[title]["gridProperties"]
        require(grid.get("rowCount")==capacity+1 and grid.get("columnCount")==len(fields) and grid.get("frozenRowCount")==1, "Grid mismatch")
    return p

def structure(metadata, blank_snapshot, capacity):
    check_capacity(capacity)
    p=props(metadata)
    if set(p)==set(HEADERS):
        check_layout(metadata, capacity)
        return []
    require(len(p)==1, "Only an empty new one-tab workbook can be scaffolded")
    title,first=next(iter(p.items()))
    require(set(blank_snapshot)=={title} and not any(v not in ("",None) for row in blank_snapshot[title] for v in row),
            "New workbook is not blank")
    ids={first["sheetId"]}
    requests=[]
    for i,(tab,fields) in enumerate(HEADERS.items()):
        sid=first["sheetId"] if i==0 else next(x for x in range(1,100) if x not in ids)
        ids.add(sid)
        prop={"sheetId":sid,"title":tab,"gridProperties":{"rowCount":capacity+1,"columnCount":len(fields),"frozenRowCount":1}}
        requests.append({"updateSheetProperties":{"properties":prop,"fields":"title,gridProperties"}} if i==0
                        else {"addSheet":{"properties":prop}})
    return requests

def seed(records, metadata, blank_snapshot, capacity):
    p=check_layout(metadata,capacity)
    rows=source_rows(records,capacity)
    require(set(blank_snapshot)==set(rows), "Snapshot must include every tab")
    require(not any(v not in ("",None) for tab in blank_snapshot.values() for row in tab for v in row),
            "Destination contains values; refuse to overwrite")
    generated=formulas(capacity)
    requests=[]
    for title,header in HEADERS.items():
        sid=p[title]["sheetId"]
        all_rows=[]
        for r in range(1,capacity+2):
            data=rows[title][r-1] if r<=len(rows[title]) else []
            cells=[]
            for c in range(1,len(header)+1):
                formula=generated.get(title,{}).get((r,c))
                value=data[c-1] if c<=len(data) else ""
                cells.append({"userEnteredValue":{"formulaValue":formula}} if formula else
                             {"userEnteredValue":{"stringValue":value}} if value!="" else {})
            all_rows.append({"values":cells})
        requests.append({"updateCells":{"start":{"sheetId":sid,"rowIndex":0,"columnIndex":0},"rows":all_rows,"fields":"userEnteredValue"}})
        requests.append({"repeatCell":{"range":{"sheetId":sid,"startRowIndex":0,"endRowIndex":1},
          "cell":{"userEnteredFormat":{"backgroundColor":{"red":0.89,"green":0.93,"blue":0.97},"textFormat":{"bold":True}}},
          "fields":"userEnteredFormat(backgroundColor,textFormat)"}})
        requests.append({"updateDimensionProperties":{"range":{"sheetId":sid,"dimension":"COLUMNS","startIndex":0,"endIndex":len(header)},
                         "properties":{"pixelSize":160},"fields":"pixelSize"}})
    requests.append({"setDataValidation":{"range":{"sheetId":p["Tasks"]["sheetId"],"startRowIndex":1,"endRowIndex":capacity+1,
                      "startColumnIndex":3,"endColumnIndex":4},
                     "rule":{"condition":{"type":"ONE_OF_LIST","values":[{"userEnteredValue":s} for s in ("not_started","in_progress","blocked","done")]},
                             "strict":True,"showCustomUi":True}}})
    for title,col in DERIVED.items():
        requests.append({"addProtectedRange":{"protectedRange":{
            "range":{"sheetId":p[title]["sheetId"],"startRowIndex":1,"endRowIndex":capacity+1,
                     "startColumnIndex":col,"endColumnIndex":len(HEADERS[title])},
            "description":"Derived formula cells; do not edit", "warningOnly":True}}})
    return requests

def pad(row,width):
    require(len(row)<=width,"Unexpected extra columns")
    return list(row)+[""]*(width-len(row))

def snapshot_headers(snapshot):
    require("Tasks" in snapshot and snapshot["Tasks"], "Missing Tasks header")
    if snapshot["Tasks"][0] == LEGACY_HEADERS["Tasks"]:
        return LEGACY_HEADERS
    require(snapshot["Tasks"][0] == HEADERS["Tasks"], "Tasks header mismatch")
    return HEADERS

def export(snapshot, capacity):
    check_capacity(capacity)
    headers_map=snapshot_headers(snapshot)
    require(set(snapshot)==set(headers_map),"Snapshot must include every tab")
    for title,headers in headers_map.items():
        require(snapshot[title] and snapshot[title][0]==headers,"Header mismatch: "+title)
        require(len(snapshot[title])<=capacity+1,"Extra rows: "+title)
    start={}
    for row in snapshot["START HERE"][1:]:
        k,v=pad(row,2)
        if not k and not v: continue
        require(k and k not in start,"Duplicate/missing metadata key")
        start[k]=v
    base_keys={"schema_version","workspace","capacity","extra_json"}
    # The original nine-column release had only metadata, before guidance rows were added.
    # Accept exactly that known legacy shape for export; current layouts still require all guidance.
    known_legacy=headers_map is LEGACY_HEADERS and set(start)==base_keys
    current_entry=set(start)==base_keys|set(ENTRY) and all(start[k]==v for k,v in ENTRY.items())
    require((known_legacy or current_entry) and start["capacity"]==str(capacity),"Metadata mismatch")
    result=json.loads(start["extra_json"])
    require(isinstance(result,dict) and not set(result)&{"schema_version","workspace",*(v[0] for v in COLLECTIONS.values())},"Invalid extra metadata")
    result.update(schema_version=start["schema_version"],workspace=start["workspace"])
    for title,(key,fields) in COLLECTIONS.items():
        if title=="Tasks" and headers_map is LEGACY_HEADERS:
            fields=LEGACY_TASK_FIELDS
        result[key]=[]
        for raw in snapshot[title][1:]:
            row=pad(raw,len(fields)+1)
            if not any(row): continue
            require(all(isinstance(v,str) for v in row),"Source cells must be text")
            extra=json.loads(row[-1]) if row[-1] else {"extra":{},"absent":[]}
            require(isinstance(extra["extra"],dict) and not set(extra["extra"])&set(fields+["depends_on"]),"Invalid extra fields")
            require(isinstance(extra["absent"],list) and set(extra["absent"])<=set(fields),"Invalid absent fields")
            obj=dict(extra["extra"])
            obj.update({k:v for k,v in zip(fields,row) if v or k not in extra["absent"]})
            typed=extra.get("typed",{})
            require(typed=={} or (key=="context" and typed=={"read_when":"array"} and "read_when" in obj)
                    ,"Unsupported typed source field")
            if typed:
                obj["read_when"]=json.loads(obj["read_when"])
                require(isinstance(obj["read_when"],list),"Typed read_when must be an array")
            if key=="tasks": obj["depends_on"]=[]
            result[key].append(obj)
    tasks={t["id"]:t for t in result["tasks"]}
    deps=set()
    for raw in snapshot["Dependencies"][1:]:
        a,b,status=pad(raw,3)
        if not a and not b:
            require(not status,"Unexpected dependency check")
            continue
        require(a in tasks and b in tasks and (a,b) not in deps, "Missing or duplicate dependency")
        deps.add((a,b)); tasks[a]["depends_on"].append(b)
        expected="done" if tasks[b]["status"]=="done" and tasks[b].get("receipt") else "waiting"
        require(status==expected,"Dependency formula readback mismatch")
    readiness=verify_records(result)["ready"]
    # Check full derived grid, not just positive ready IDs.
    for i in range(1,capacity+1):
        taskrow=pad(snapshot["Tasks"][i],len(headers_map["Tasks"])) if i<len(snapshot["Tasks"]) else [""]*len(headers_map["Tasks"])
        actual=pad(snapshot["Ready"][i],2) if i<len(snapshot["Ready"]) else ["",""]
        t=tasks.get(taskrow[0])
        expected=["",""] if t is None else [t["id"],"ready" if t["id"] in readiness else "not_ready"]
        require(actual==expected,"Ready formula readback mismatch")
    source_rows(result,capacity)
    return result

def verify_formula_snapshot(snapshot,capacity):
    for title, cells in formulas(capacity, legacy=snapshot_headers(snapshot) is LEGACY_HEADERS).items():
        require(title in snapshot,"Missing formula tab")
        for (r,c),formula in cells.items():
            require(len(snapshot[title])>=r and len(snapshot[title][r-1])>=c and snapshot[title][r-1][c-1]==formula,
                    "Formula missing or changed at "+title+" "+str((r,c)))
    # FORMULA alone cannot distinguish literal text starting '=' from formulas in inputs.
    # Verify typed source cells using grid data separately before trusting a live import.
    return True

def verify_typed_grid(metadata, capacity, snapshot=None):
    """Accept bounded API Sheets.get grid data with userEnteredValue for every tab."""
    header_map = snapshot_headers(snapshot) if snapshot is not None else (
        LEGACY_HEADERS if props(metadata).get("Tasks",{}).get("gridProperties",{}).get("columnCount")==len(LEGACY_HEADERS["Tasks"]) else HEADERS)
    check_layout(metadata,capacity,header_map)
    expected=formulas(capacity,legacy=header_map is LEGACY_HEADERS)
    found=set()
    for sheet in metadata["sheets"]:
        title=sheet["properties"]["title"]
        require(len(sheet.get("data",[]))==1,"Exactly one full range required per tab")
        block=sheet["data"][0]
        require(block.get("startRow",0)==0 and block.get("startColumn",0)==0,"Full grid must begin at A1")
        data=block.get("rowData",[])
        require(len(data)<=capacity+1,"Unexpected grid rows")
        for r in range(1,capacity+2):
            row=data[r-1].get("values",[]) if r<=len(data) else []
            require(len(row)<=len(header_map[title]),"Unexpected grid columns")
            for c in range(1,len(header_map[title])+1):
                cell=row[c-1] if c<=len(row) else {}
                value=cell.get("userEnteredValue",{})
                formula=expected.get(title,{}).get((r,c))
                if formula:
                    require(value=={"formulaValue":formula},"Derived formula typed mismatch")
                    found.add((title,r,c))
                else:
                    require(not value or set(value)=={"stringValue"},"Source cells must be literal text, never formulas")
                    if snapshot is not None:
                        rows=snapshot[title]
                        raw=rows[r-1] if r<=len(rows) else []
                        observed=raw[c-1] if c<=len(raw) else ""
                        require(value.get("stringValue","")==observed,"Typed and effective source snapshots differ; reopen")
    require(len(found)==sum(map(len,expected.values())),"Missing typed formulas")
    return True

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=["structure","seed","export","formulas","manual"])
    parser.add_argument("--capacity",type=int,default=100)
    parser.add_argument("--records",type=Path)
    parser.add_argument("--metadata",type=Path)
    parser.add_argument("--snapshot",type=Path)
    parser.add_argument("--formula-snapshot",type=Path)
    parser.add_argument("--grid",type=Path)
    args=parser.parse_args()
    def load(p): return json.loads(p.read_text(encoding="utf-8"))
    try:
        cap=args.capacity
        if args.command=="structure": result=structure(load(args.metadata),load(args.snapshot),cap)
        elif args.command=="seed": result=seed(load(args.records),load(args.metadata),load(args.snapshot),cap)
        elif args.command=="export":
            require(args.formula_snapshot is not None and args.grid is not None,"Supply formula and typed grid readback as well as effective values")
            snapshot=load(args.snapshot)
            verify_typed_grid(load(args.grid),cap,snapshot)
            verify_formula_snapshot(load(args.formula_snapshot),cap)
            result=export(snapshot,cap)
        elif args.command=="formulas": result={t:{f"{r},{c}":f for (r,c),f in vals.items()} for t,vals in formulas(cap).items()}
        else: result=source_rows(load(args.records),cap)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0
    except (ValueError,KeyError,TypeError,OSError,AttributeError) as exc:
        print("Not verified: "+str(exc),file=sys.stderr)
        return 1

if __name__=="__main__":
    raise SystemExit(main())
