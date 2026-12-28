# Composio — recommended optional cross-provider connector

- Why: one discovery and execution surface for many authorized apps.
  - Particularly useful when a ChatGPT, Claude or other compatible host has different native connector coverage, or when a workflow spans GitHub, Drive and Sheets.
- Not required: the starter file, local registry, native GitHub/Google connectors and direct Worker adoption still work without Composio where their capabilities are separately available.
- Reference: [Composio Connect](https://docs.composio.dev/docs/composio-connect), [Toolkits](https://docs.composio.dev/docs/toolkits), [Authentication](https://docs.composio.dev/docs/authentication).
  - Follow the current host-specific setup; tool names, scopes, costs and availability can change.

## Discover, authorize, qualify

1. Inspect the current host.
   - If Composio tools are already exposed, use that surface; otherwise offer the current official host setup or native/manual alternative.
   - Installing software, connecting accounts or granting additional scopes requires the person's express choice.
   - Do not assume another provider or account shares access.
2. Search the actual needed actions with `COMPOSIO_SEARCH_TOOLS` (or the equivalent exposed by the host).
   - Read complete schemas before execution; use returned tool names, not guessed endpoints.
   - Record the chosen route and supported actions.
3. Inspect connected accounts and the exact target.
   - If needed request the authorization link via the connection-management tool; the person authenticates directly.
   - Do not copy credentials, tokens or auth links into files.
   - Use the minimum adequate scopes; verify connection active and intended account.
4. Execute only the selected authorized action.
   - Confirm the saved result with a distinct read.
   - After timeout or unclear result, read the target before retrying with the same operation identity.
   - Batch only independent actions; order dependent ones.
5. Record verified capabilities in the private profile: host, provider/toolkit, action, account label, destination, scope, result and evidence.
   - Keep native and Composio receipts separate; revoke stale or unnecessary grants and recheck on host/account changes.

## Starter integration bundle (choose only what is useful)

| Capability | Initial benefit | Qualify first |
|---|---|---|
| Composio | Discover authorized tools across apps | Discovery, account identity, allowed read and scoped write/readback |
| GitHub toolkit or native connector | Private working repo and continuity | Branch/ref read, validated commit and non-force update, exact readback |
| Google Drive toolkit or native connector | Optional private files, evidence, independent backups | Create/read exact contents in an approved private folder, recovery |
| Google Sheets toolkit or native connector | Optional registry and tabular overview | Actual named-range read, scoped write/readback, formulas and export |

- Do not connect everything in advance.
  - Each connected service is a data-sharing decision.
  - Check restrictions, account limits and costs (no automatic paid upgrade).

## Registry-specific route

- A connector that only retrieves files is read-only for the registry. Stage operations as JSON; an authorized publisher can validate and publish them.
- For Git-backed concurrent registry writes: the publisher needs complete canonical-state replay, a base tree at the pinned current head, a validated new event blob/tree, a single-parent commit on that head, non-force ref advance, and independent readback.
  - Discover these operations from the current connector.
  - Do not use an action that transparently rebases or retries an unvalidated registry operation.
  - If any requirement is missing, use a trusted CLI publisher or designate one manual writer.
  - Connected synthetic Git-data publication and native pinned readback were qualified; other hosts/accounts/actions require their own receipt.
- For Sheets: verify named ranges and read back exact changes; the connector does not create exclusive claim semantics.
  - For Drive: verify file contents and chosen folder, not only a success response.
- Composio is a bridge, not a source of truth, a database, an authentication boundary for your registry, or permission to use every app.
  - Switching routes must not create another writer or duplicate a change.

## Acceptance and recovery

- Read-only discovery, authorized account selection, harmless scoped write/readback and second-session use must be demonstrated for each host/action you rely on.
- Test revoked/missing access, wrong target, uncertain write and return to a manual or native route.
  - Only the exact affected capability is unavailable; other routes remain useful.
- Current status: connected synthetic Git, Sheets and Drive routes tested; separate host/account identity, authorization and cross-provider continuation not qualified.
