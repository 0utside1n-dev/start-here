# Research, tests and review

- Trigger: investigation, uncertain capability, experiment, build/release or material claim.
- Inputs: exact question, prior evidence, relevant standards/source, success condition.
- Output: source ledger, tested gap, findings and actionable dispositions.

## Research loop

1. Lookup prior tasks/decisions/context and evaluated alternatives.
2. Search primary documentation, standards, source code, advisories or papers; secondary leads labelled.
3. Log question → sources → answer found → remaining gap.
4. Each consequential claim: source locator, exact version/section or short marker, observed time, read route; full read vs excerpt.
5. Distinguish observed / inferred / hypothesized / unknown; conflicting sources remain visible.
6. If answer already established → reuse; else smallest authorized deciding test.
7. Test: expected, exact input/version, environment, action, actual result, evidence, fail/skipped/unrun, reproducibility.
8. Failure of one route ≠ impossible; inspect actual error, official limitations, alternatives and cost; no paid fallback without authorization.

## Review

- Self-check → every acceptance criterion against actual artifact and evidence.
- Independent review → fresh context, scoped source/build, no author chain; verify returned evidence.
- Dispute → pin exact claim and revision; evidence resolves fact; owner resolves policy/tradeoff.
- Output: findings by priority, accepted/rejected reason, correction, check, remaining owner/actor.
- Design/plan/template/tool → readiness separate from installed consumer use; no unrun-as-pass.

## Optional portable finding attachment

- Store the packet as a private attachment in the current authorized store; use the existing task or handoff's text evidence field to reference its stable ID, locator and version. For a compact manual route, serialize the fields in plain text. Do not replace existing text evidence/receipt fields with nested JSON. No separate tracker or new prerequisite.
- For an ongoing investigation, capture:
  - Packet: stable ID; question; exact scope; limits.
  - Source: stable ID; locator; revision (explicit mutable label if no immutable pin); marker; observed time with offset; route; access (read, excerpt, unavailable); rights and basis; use (reference, adapt, copy, exclude).
  - Finding: observed / inferred / disputed / unknown; source IDs; claim, uncertainty; review state, actor/role, basis and limits; disposition and next action.
  - Effect when relevant: target, revision, expected and actual result, readback, limitations, observed/failed/skipped/unrun. Applied requires accepted review and observed effect; proposed, declined and open remain visible.
- Manual route: use these fields in the current private record. Exact source not available → record unavailable, do not infer its content.
- Optional offline route: validate an existing JSON packet with `python tools/workspace.py evidence PATH`. [Worked evidence packet](../examples/research-evidence.json).
  - Read-only structural check, not evidence verification or permission. Source rights and review are reported claims; independently check before relying on them.
  - Record rights separately from visibility. Unknown rights permit references, not copying or adaptation; preserve original evidence and qualifying limitations.
  - Do not mark a finding applied because it was drafted, reviewed or published. Check the intended consumer effect and record the actual result.
