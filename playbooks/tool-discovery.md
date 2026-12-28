# Tool / connector / plugin discovery

- Trigger: new action, capability gap, changed host, failed route.
- Inputs: desired outcome, exact operation, private profile, capability map, actual tool inventory.
- Output: qualified action route or safe fallback.

## Route selection

1. Reuse working procedure first; context lookup before new tool or script.
2. Define operation independently of provider: read / write / execute / publish / connect / wake.
3. Discover actual exposed tools and supported methods; inspect input schema and output evidence.
4. Compare native service, optional connector hub (including Composio), local helper, manual fallback.
5. Select smallest sufficient action, not entire account access; verify destination and authority.
6. Distinguish package documented, exposed, eligible, connected, configured, verified, authorized.
7. Verify version, actual scope, costs/limits, data sensitivity, runtime and expected readback.
8. Missing or revoked route → preserve work; no speculative calls, unrequested install or paid fallback.

## Durable profile

- Store observed capability, exact account/target reference, source/version, date, evidence, limitations.
- Permission is separate from observation; no tokens in profile.
- Recheck after version/target/access change or stale evidence.
- New reusable tool → module lifecycle; skill wrapper follows same underlying rules.
