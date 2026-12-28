# Installation and integration qualification

- Trigger: install, update, enable plugin/skill/connector, provision runtime, deploy or adopt.
- Inputs: required capability, source/version, existing alternative, actual environment and scope.
- Output: versioned receipt; failed/partial state, rollback or qualified install.

## Preflight

- Reuse whole approach before building bespoke components; assess fit/gaps and rights.
- Review upstream source, release, licensing, maintainership, security and execution effects.
- Select exact host/runtime, dependency versions, account/target, privileges, cost ceiling.
- Determine whether required authorization exists; show scope and effect for new consequential change.
- Private/synthetic test destination first; no real secrets, broad permissions or live writes by default.
- Plan readback, negative tests, rollback/revoke and preserved previous working route.

## Apply / qualify

1. Plan or dry-run where available; inspect actual planned objects and effects.
2. Apply scoped action; keep exact version and receipt; isolate failed step.
3. Check actual exposed behavior, permitted read/write, denied out-of-scope action, exact readback.
4. Test interrupted retry, recovery and revoke where applicable.
5. New session consumes expected state/workflow; installation alone is not adoption.
6. Record verified operation scope / host / version / destination; mark missing checks unrun.
7. Update profile only from observed evidence; retain candidate/manual fallback for other hosts.
