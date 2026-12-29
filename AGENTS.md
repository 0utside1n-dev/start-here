# Agent entry

## Consumer mode — build or resume a private workspace

1. Read: START-HERE.md → STATUS.md → current private rules/profile/records.
2. Identify: outcome, limits, done-when, actual authority, active claim, current capability.
3. Route:
   - Ordinary chat / manually supplied file → standalone kernel.
   - Existing private workspace → its authoritative state and installed module index.
   - New workspace → capability graph; smallest sufficient route or user's selected advanced route.
   - Optional local entry resolver: see tools/README.md; combines route and action-specific task inspection, never changes authority.
4. Select:
   - catalog/capabilities.json → required dependencies, candidates, action-triggered modules.
   - Private profile → observed receipts, target/version and revoked or stale state.
   - Verify actual tools and current permission; no implicit access or connector setup.
5. Execute: START HERE A–E; apply selected playbooks; verify actual saves and behavior.
6. Continue: durable handoff, accountable residuals, no completion without required evidence.

## Maintainer mode — change this public kit

- Trigger: user explicitly asks to improve the kit itself.
- Scope: public generic source, synthetic fixtures, exact named requirements.
- Change: source catalog + operating modules + recipes + templates + checks together.
- Verify:
  - python3 tools/workspace.py catalog --write
  - python3 tools/workspace.py check
  - python3 tools/workspace.py sources --privacy (maintainers only; inspect history, rights and binary assets separately)
  - python3 -m unittest discover -s tests
  - node --test worker/test.mjs (Worker relevant changes)
  - inspect changed behavior, exact tree, privacy/rights and links.
- Release: isolated branch; reviewed exact diff; actual checks; PR; read back merged tree.
- Boundaries: no private state, credentials, unrelated live system changes, paid fallback or unsupported claims.
- Consumer permissions do not authorize public-maintainer work; maintainer authorization does not grant access to consumer workspaces.
