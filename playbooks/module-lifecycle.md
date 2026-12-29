# Context module lifecycle

- Trigger: create, revise, adopt, replace, revoke a playbook, skill, tool, plugin or context module.
- Inputs: existing catalog, purpose, current canonical rule, proposed delta, evidence.
- Output: one canonical module + synchronized catalog/consumers; explicit qualification status.

## Module record

| Field | Use |
|---|---|
| ID · kind · title | Stable identity; tool/skill/connector/plugin/workflow/context/runtime |
| Purpose · triggers | Exact action when useful; avoid universal preload |
| Requires · optional | Real prerequisites and compatible alternatives |
| Version · source locator · hash/pin | Exact authoritative artifact |
| Status · evidence | Candidate / documented / tested / adopted / superseded / revoked; distinct from permission |
| Scope · authority · provenance | Applicable workspace, rights, owner and source |
| Fallback · replacement | Manual route or successor; migration/rollback |

## Change steps

1. Lookup existing purpose; prefer edit or reuse over duplicates.
2. Compare individual clauses: owner decisions, warnings, limits, material removals/additions.
3. Core policy → authoritative kernel; host binding → adapter; evidence → separate receipt.
4. Version changed source; update index metadata, copies/pointers, dependencies and trigger tests.
5. Verify file/hash and regenerated view; fresh consumer loads intended version for relevant action.
6. Adoption → demonstrate actual use; unrun test remains unrun.
7. Retain previous revision and replacement reference; revoke invalid capability observations.
8. Do not change user rules or grant new permissions by installing a module.

## Existing local bundle

- Preview exact managed source and target pins; identify added, changed and retired payloads.
- Stage and verify before switching; preserve the previous revision and private workspace overlay.
- Reopen the installed index by action; use the read-only diagnostic for actual recorded scope and version mismatches.
- Update host/account qualification only from a new observed effect; preserve prior receipts. Actual permission revocation is separate.
- See [staged update and rollback](../tools/README.md#existing-workspace-inspect-stage-activate-and-roll-back).
