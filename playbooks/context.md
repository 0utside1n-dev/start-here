# Context discovery

- Trigger: session start, authority change, capability change, tool/method selection.
- Inputs: current task/action, active profile, module catalog, exact owner decisions.
- Output: minimal current context load and lookup receipt.

## Select

1. Read kernel + current task, claim/dependencies, restrictions and last relevant handoff.
2. Find by purpose/action, not by filename memory or generic keyword alone.
   - The optional entry resolver scopes navigation to the chosen route and true dependencies; other selected capabilities are not assumed installed or required.
   - Supplied host/current receipts and an installed module index are observations for lookup, not proof of authority. Use the standalone kernel if the helper is unavailable.
3. For each fitting module: ID, kind, source status, version, locator/content pin, explicit trigger and required capabilities; inspect the source trust/license/scope and fallback. Source status is not a private adoption receipt.
4. Open applicable current source; compare installed content and applicability pins to the chosen version. Missing or changed modules are named for reconciliation rather than silently withheld; use the current verified source or manual fallback. Do not infer authority from installed guidance. Follow cited necessary constraints one level at a time.
5. Separate core doctrine, provider binding, executable tool, skill wrapper, template, evidence.
6. Load only operationally needed content; link evidence and large sources instead of preloading.
7. Candidate/draft/proposed or legacy missing status → lookup lead only; adopted/active → matching navigation; revoked/superseded → do not select. Append an explicit replacement or revocation with prior IDs; no silent reactivation or confusing navigation with consent.
8. Disagreement → current canonical rule wins within owner scope; record conflict and meaning changes.

## Record

- Selected module IDs + versions/pins; actual action/why; missing/stale routes.
- If no fit → document gap; use safe manual route or propose new module.
- Context index is navigation; never authorization or proof of execution.
