# System architecture

- Aim: continuity without dependence on provider memory; progressive capability without mandatory complexity.
- Authority: private workspace rules + exact owner decisions + one authoritative record.
- Public kit: reusable instructions, executable helpers, synthetic examples; no private state.

## Layers and boundaries

```mermaid
flowchart TD
  O[Owner intent and limits] --> K[Operating kernel]
  K --> X[Action-triggered context]
  X --> T[Task admission and execution plan]
  T --> R[Selected authoritative registry]
  R --> E[Verified evidence and handoff]
  E --> N[Fresh session reopens current state]
  N --> K
  A[Optional provider and tool adapters] -. scoped actions .-> T
  B[Independent backup] -. verified export and restore .-> R
```

| Layer | Owns | Does not own |
|---|---|---|
| Kernel | General operating contract | Provider credentials |
| Owner decisions | Exact permissions, boundaries, supersession | Observed tool availability |
| Context catalog | Purpose, triggers, dependencies, version, source | Action permission |
| Registry | Current task state, stable IDs, claims, history | Model/provider identity unless enforced |
| Adapter | Specific authorized I/O or execution | Task authority |
| Evidence | What was observed/check result | Unproven completion |
| Inbox | Messages, acknowledgement, reported action | Task status, owner consent |

## Capability graph

- Core: portable state + handoff + owner authority.
- File/provider route: no Git, Sheets or connector required.
- Git: local event format, optional private repository and connected publisher; SQLite derived view only.
- Sheets/Drive: separate storage/connection capabilities, single designated writer until enforced.
- Worker: compatible gateway, deployment (new install only), recoverable backup, service role and transactional claims; no forced Git/Sheets.
- Collaboration: explicit assignments, task claims and receipts; optional inbox and qualified transport.
- Dependencies: machine source `catalog/capabilities.json`; levels descriptive only.
- Install-state: private profile; structured effect observations by host/account/target/route/scope/version/action/time, compared to separately supplied current context; revocation or stale observation limits affected route only. Offline source and selected payloads are content-pinned separately from operation evidence.

## Lifecycle

| Phase | Record / check | Failure or gap |
|---|---|---|
| Enter | Current source + owner intent | Ask only for actual missing decision |
| Admit | Task readiness, verified claim | Do not overlap; choose independent work |
| Select | Relevant modules + actual tools | Manual/qualified alternate |
| Execute | Scoped effect | Hold affected step; preserve evidence |
| Verify | Exact saved readback and behavior | No completion claim |
| Handoff | Verified effects + next action | Staged unsaved update if needed |
| Recover | Backup + replay + single authority | Stop cutover, reconcile |

## Maintenance

- One source for each operational module; generated catalog views.
- Private project overlay contains local authority, destinations, installed observations, task records.
- Core module changes → version, scope comparison, trigger checks and fresh consumer.
- Backend changes → validated portable export, restored independent candidate, authority cutover only after qualification.
- Local/candidate status remains explicit; see [STATUS](../STATUS.md).
