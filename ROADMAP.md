# Maintainer roadmap — evidence and remaining proof

- Canonical source: [catalog/roadmap.json](catalog/roadmap.json); this view is generated.
- Read [current qualification status](STATUS.md) for evidence details. These are public kit improvement gaps, not a user's task registry or compulsory steps.
- Verified-bounded = an observed scoped increment, not general adoption. Related gaps are links for context, not prerequisites.

<a id="g01"></a>

## G01 — Portable record and operation contract

- State: **partial**
- Capabilities: `workspace.core`, `registry.repo`, `registry.worker.install`
- Observed: Local record/dependency/claim/history behavior and Python/JavaScript parity verified.
- Evidence / lead: [records.md](docs/records.md) · [test_worker_parity.py](https://github.com/0utside1n-dev/start-here/blob/096fc8fd6f2c1e0bfa147d73062aeda100a32405/tests/test_worker_parity.py)
- Remaining: Actual selected remote backend and independent client parity.
- Next proof: Compare same typed fixture and actual exported state across qualified backends.
- Related: [G19](#g19)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g02"></a>

## G02 — Typed Sheets state and readiness

- State: **partial**
- Capabilities: `registry.sheets`, `connector.google`, `connector.google.drive`, `connector.google.sheets`
- Observed: Connected synthetic original-layout export, current-layout restore, typed cells/formulas and residual-claim readiness readback.
- Evidence / lead: [sheets-registry.md](docs/sheets-registry.md) · [11](https://github.com/0utside1n-dev/start-here/pull/11)
- Remaining: Separate account denial and real-user migration not verified.
- Next proof: Reopen exact current workbook with independently scoped authorized client; verify typed state and denied operations.
- Related: [G19](#g19)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g03"></a>

## G03 — Dependency-closed pinned reference bundles

- State: **verified-bounded**
- Capabilities: `workspace.core`, `storage.files`
- Observed: Offline generation, selected runtime packages, complete content pins and current module index verified.
- Evidence / lead: [README.md](tools/README.md) · [test_workspace.py](https://github.com/0utside1n-dev/start-here/blob/096fc8fd6f2c1e0bfa147d73062aeda100a32405/tests/test_workspace.py) · [12](https://github.com/0utside1n-dev/start-here/pull/12)
- Remaining: Ordinary host adoption and publisher authenticity are separate.
- Next proof: Reopen the exact pinned bundle with an independent eligible consumer.
- Related: [G07](#g07), [G14](#g14)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g04"></a>

## G04 — Current operation qualification receipts

- State: **verified-bounded**
- Capabilities: `workspace.core`, `connector.github`
- Observed: Local receipt scope matching rejects version/action/host/account/target/route/expiry drift and revoked observations.
- Evidence / lead: [README.md](tools/README.md) · [test_bundle_lifecycle.py](https://github.com/0utside1n-dev/start-here/blob/096fc8fd6f2c1e0bfa147d73062aeda100a32405/tests/test_bundle_lifecycle.py) · [12](https://github.com/0utside1n-dev/start-here/pull/12)
- Remaining: Actual account access and permission/credential revocation not established by a receipt.
- Next proof: Check real observed action and denial under the selected scope; record historical versus current evidence.
- Related: [G13](#g13), [G15](#g15)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g05"></a>

## G05 — History anchors and conditional publication

- State: **partial**
- Capabilities: `registry.repo`, `repo.github`
- Observed: Local independently retained history anchors reject rewrites; synthetic connected publication and readback observed.
- Evidence / lead: [git-registry.md](docs/git-registry.md) · [github-connected-registry.md](docs/github-connected-registry.md)
- Remaining: Connected cross-session ancestry, distinct-publisher denial and branch controls.
- Next proof: Use independent current connector readback and retained anchor; prove rejection of divergent history.
- Related: [G13](#g13), [G19](#g19)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g06"></a>

## G06 — Exact recovery and portable migration

- State: **partial**
- Capabilities: `registry.repo`, `registry.worker.install`, `registry.sheets`, `backup.external`
- Observed: Local exact claim recovery and Git/SQLite/Sheets mapping rehearsal, including reverse migration and stale holder denial.
- Evidence / lead: [test_migration.py](https://github.com/0utside1n-dev/start-here/blob/096fc8fd6f2c1e0bfa147d73062aeda100a32405/tests/test_migration.py) · [9](https://github.com/0utside1n-dev/start-here/pull/9) · [11](https://github.com/0utside1n-dev/start-here/pull/11)
- Remaining: Remote restore and actual exclusive-writer authority switch unrun.
- Next proof: Rehearse selected backend, compare archive and both exports, retain source and verify stale writer denial.
- Related: [G19](#g19)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g07"></a>

## G07 — One-entry current task continuation

- State: **partial**
- Capabilities: `workspace.core`, `storage.files`, `host.library.chatgpt`
- Observed: Local action-specific entry and independently invoked fresh-context helpers continued manually transferred and native Library records; designated writer verified saved results.
- Evidence / lead: [first-handoff.md](examples/first-handoff.md) · [10](https://github.com/0utside1n-dev/start-here/pull/10) · [14](https://github.com/0utside1n-dev/start-here/pull/14)
- Remaining: Ordinary independently initiated provider sessions and real user use remain unverified.
- Next proof: Use only public entry and current private reference in an independently initiated ordinary host.
- Related: [G13](#g13), [G14](#g14)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g08"></a>

## G08 — Explicit module lifecycle and navigation

- State: **verified-bounded**
- Capabilities: `workspace.core`
- Observed: Actual prior bundle omitted decision module for revoke; new selector identifies missing, bytes/version/applicability/metadata drift; upgraded bundle reads intended guides only.
- Evidence / lead: [module-lifecycle.md](playbooks/module-lifecycle.md) · [test_module_navigation.py](https://github.com/0utside1n-dev/start-here/blob/096fc8fd6f2c1e0bfa147d73062aeda100a32405/tests/test_module_navigation.py) · [13](https://github.com/0utside1n-dev/start-here/pull/13)
- Remaining: Different real host/account and private context adoption remain separate.
- Next proof: Use an independent selected host with changed action and recorded current module pin.
- Related: [G07](#g07), [G13](#g13)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g09"></a>

## G09 — Resumable setup, upgrade and rollback

- State: **verified-bounded**
- Capabilities: `storage.files`
- Observed: Actual previous-release local folder upgraded, reopened, rolled back; private record and overlay intact; interruption regressions pass.
- Evidence / lead: [test_bundle_lifecycle.py](https://github.com/0utside1n-dev/start-here/blob/096fc8fd6f2c1e0bfa147d73062aeda100a32405/tests/test_bundle_lifecycle.py) · [12](https://github.com/0utside1n-dev/start-here/pull/12)
- Remaining: Legacy partial masters, concurrency, remote updates and power-loss guarantee not established.
- Next proof: Keep single writer; verify old/new pins and actual effect in chosen authorized host.
- Related: [G03](#g03), [G10](#g10)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g10"></a>

## G10 — Doctor and stale/revoked observations

- State: **verified-bounded**
- Capabilities: `workspace.core`, `storage.files`
- Observed: Read-only diagnostic distinguishes selected, bundled, scoped receipt match and unknown after rollback.
- Evidence / lead: [README.md](tools/README.md) · [12](https://github.com/0utside1n-dev/start-here/pull/12)
- Remaining: Actual external revocation and access denial unrun.
- Next proof: Compare real current account/action/target and negative effect with independent receipt.
- Related: [G04](#g04), [G13](#g13)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g11"></a>

## G11 — Research source to reviewed finding and actual application

- State: **partial**
- Capabilities: `workspace.core`
- Observed: Optional portable evidence attachment records source identity/access/rights, finding/review, disposition and observed or unrun consumer effect; read-only structure validation and an actual bounded public roadmap correction case.
- Evidence / lead: [research-review.md](playbooks/research-review.md) · [evidence-receipt.md](templates/evidence-receipt.md) · [research-evidence.json](examples/research-evidence.json)
- Remaining: Independent ordinary research consumer and other discovery routes, broader source-family rights disposition and durable adoption in the selected task store.
- Next proof: Use the same packet fields on a new source question in a fresh ordinary consumer session; verify actual save/readback and subsequent application, not just structural validation.
- Related: [G18](#g18), [G20](#g20)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g12"></a>

## G12 — Optional operational records

- State: **partial**
- Capabilities: `workspace.core`
- Observed: Opt-in typed concern events use existing claimed progress, preserve append-only lifecycle, and project current task concerns. Local Git replay, Sheets extra JSON round-trip and Worker role-scoped HTTP/SQLite checks preserve evidence without a new task store.
- Evidence / lead: [records.md](docs/records.md) · [concern-progress.json](examples/concern-progress.json)
- Remaining: Ideas, schedules, approval requests and review journal remain candidate designs; native connected concern persistence and ordinary adopter use unverified. No automatic approval or scheduling.
- Next proof: Use a selected real private workflow only with existing scoped authority; qualify another extension only when a concrete need warrants it.
- Related: [G19](#g19)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g13"></a>

## G13 — Actual provider continuation routes

- State: **partial**
- Capabilities: `host.project`, `host.library.chatgpt`, `connector.composio`, `connector.github`, `connector.google.sheets`, `connector.google`, `connector.google.drive`
- Observed: Native Library versions 0–3, two independently invoked fresh-context helpers and designated writer readback; connected synthetic Sheets/Git and optional Composio evidence.
- Evidence / lead: [providers.md](recipes/providers.md) · [11](https://github.com/0utside1n-dev/start-here/pull/11) · [14](https://github.com/0utside1n-dev/start-here/pull/14)
- Remaining: Ordinary independent Project/Library UI and separate provider/account tests; real-user workflow.
- Next proof: Two genuinely initiated authorized provider sessions retrieve same current record, save/reopen, distinguish fallback and denial.
- Related: [G07](#g07), [G15](#g15)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g14"></a>

## G14 — Public link and pinned release entry

- State: **partial**
- Capabilities: `workspace.core`
- Observed: Public repository and default guide retrieved; fresh signed-out browser opened exact pinned guide and ZIP page at v0.18. Anonymous raw download returned all 34,449 bytes and matching SHA-256. Exact connected tree readback is separate evidence.
- Evidence / lead: [README.md](README.md) · [START-HERE.md](START-HERE.md) · [STATUS.md](STATUS.md) · [start-here](https://github.com/0utside1n-dev/start-here) · [START-HERE.md](https://github.com/0utside1n-dev/start-here/blob/main/START-HERE.md) · [14](https://github.com/0utside1n-dev/start-here/pull/14) · [START-HERE.md](https://github.com/0utside1n-dev/start-here/blob/3fa9eed4c5e15aa63fddc9965018e4ed6ca9cc21/START-HERE.md) · [start-here-worker-0.2.1.zip](https://github.com/0utside1n-dev/start-here/blob/3fa9eed4c5e15aa63fddc9965018e4ed6ca9cc21/worker/start-here-worker-0.2.1.zip)
- Remaining: Independent ordinary chat reader from public link completing its minimal exercise and real-user adoption.
- Next proof: Complete the minimal exercise in a fresh ordinary chat without private project context; reuse verified anonymous exact distribution evidence.
- Related: [G03](#g03), [G07](#g07)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g15"></a>

## G15 — Authenticated Worker installation or adoption

- State: **partial**
- Capabilities: `registry.worker.install`, `registry.worker.adopt`, `registry.gateway`, `cloudflare.deploy`
- Observed: Prebuilt package 0.2.1 deployed to actual isolated Workers/D1: bearer role denial, competing claims, retry, persisted progress, exact four-event restore and fresh-session readback, revocation and cleanup verified.
- Evidence / lead: [README.md](worker/README.md) · [test.mjs](https://github.com/0utside1n-dev/start-here/blob/096fc8fd6f2c1e0bfa147d73062aeda100a32405/worker/test.mjs) · [21](https://github.com/0utside1n-dev/start-here/pull/21) · [STATUS.md](STATUS.md)
- Remaining: Independent recipient installation or existing-service adoption, independent actors/provider hosts, production private gateway and owner approval interface.
- Next proof: Use exact public package in a genuinely independent authorized recipient environment, or an existing compatible service, without duplicating already verified synthetic managed-runtime checks.
- Related: [G06](#g06), [G19](#g19)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g16"></a>

## G16 — Remote inbox and recipient effect

- State: **partial**
- Capabilities: `collaboration.local-inbox`, `collaboration.inbox`
- Observed: Existing local durable ledger plus an optional authenticated loopback HTTP adapter: independent client processes verified scoped sends and reads, acknowledgement and action receipts, denial, retry, revocation and restored readback. Wake intent never dispatches.
- Evidence / lead: [local-inbox.md](docs/local-inbox.md) · [test_inbox.py](https://github.com/0utside1n-dev/start-here/blob/096fc8fd6f2c1e0bfa147d73062aeda100a32405/tests/test_inbox.py) · [inbox-http.md](docs/inbox-http.md)
- Remaining: Actual authorized external TLS/gateway and separate host identities, real cross-provider delivery and recipient action, remote wake/no-wake, remote restoration.
- Next proof: Use a selected authorized external protected transport; retain message and task authority separation, confirm actual recipient action, wake refusal and restore.
- Related: [G17](#g17)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g17"></a>

## G17 — Scoped independent coordination and swarm

- State: **partial**
- Capabilities: `collaboration.manual`, `collaboration.local-inbox`, `collaboration.inbox`
- Observed: Two independently addressed fresh-context readers actually consumed scoped loopback notes and returned actionable kit review findings. Designated coordinator verified reports, recorded scoped acknowledgement/action receipts on their behalf, closed the two review work units and restored the message/receipt copy.
- Evidence / lead: [collaboration.md](recipes/collaboration.md) · [local-inbox.md](docs/local-inbox.md) · [STATUS.md](STATUS.md)
- Remaining: Independent receiver writes, external hosts/providers, real remote delivery, bounded wake/schedule, stop and recovery in actual use.
- Next proof: Apply scoped coordination to an actual authorized external workflow with independent recipient-owned effect receipts; qualify secure delivery and stop separately.
- Related: [G12](#g12), [G16](#g16)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g18"></a>

## G18 — Source-family provenance and rights

- State: **verified-bounded**
- Capabilities: `workspace.core`
- Observed: Maintainer source-family inventory declares exact file coverage, rights basis and external reference dispositions; separate private provenance has been reconciled. Local source checks enumerate digests; selected bundles retain the inventory without forcing a consumer read. Generic optional publication screen reports only finding locations and classes.
- Evidence / lead: [LICENSE](LICENSE) · [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [sources.json](catalog/sources.json) · [release-sources.md](docs/release-sources.md)
- Remaining: Future changed candidates need current source and rights review; generic pattern screening is not complete credential/history/binary screening or copyright clearance.
- Next proof: Recheck exact changed source/license and release receipt on the next substantive reuse or publication; qualify consumer routes separately.
- Related: [G11](#g11), [G20](#g20)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g19"></a>

## G19 — Whole authoritative migration and operational restore

- State: **partial**
- Capabilities: `storage.files`, `registry.repo`, `registry.sheets`, `registry.worker.install`, `backup.external`
- Observed: Offline Git archival restore, typed mappings, local Worker/SQLite and isolated connected Sheets migration comparison. Actual managed D1 immutable event-row restoration and authenticated fresh-session comparison also verified.
- Evidence / lead: [test_migration.py](https://github.com/0utside1n-dev/start-here/blob/096fc8fd6f2c1e0bfa147d73062aeda100a32405/tests/test_migration.py) · [9](https://github.com/0utside1n-dev/start-here/pull/9) · [11](https://github.com/0utside1n-dev/start-here/pull/11) · [STATUS.md](STATUS.md)
- Remaining: Actual authoritative source freeze/cutover, single writer, permission, rollback and current independent consumer; provider archival dump/import not exercised.
- Next proof: Select only true needed backends; verify source freeze, archive/target readback, reversible adoption and stale writer denial.
- Related: [G02](#g02), [G06](#g06), [G15](#g15)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes

<a id="g20"></a>

## G20 — Evidence-backed public gap and adoption loop

- State: **partial**
- Capabilities: `workspace.core`
- Observed: Public releases link verified increments and limitations. Independent fresh-context inbox review identified and motivated two entry/navigation corrections; designated coordinator verified the reports and actual bounded outcomes. Ordinary external use remains distinct.
- Evidence / lead: [STATUS.md](STATUS.md) · [12](https://github.com/0utside1n-dev/start-here/pull/12) · [13](https://github.com/0utside1n-dev/start-here/pull/13) · [14](https://github.com/0utside1n-dev/start-here/pull/14)
- Remaining: Ordinary external/provider and real-user use of a corrected workflow; keep source, change, outcome and residuals linked.
- Next proof: Use the corrected route in an ordinary authorized independent workflow, capture actual effect and update the canonical gap evidence.
- Related: [G11](#g11), [G18](#g18)
- Owner: kit maintainer/contributor; actual user grants remain separate
- Reopen when: Relevant source, capability, scope, version or observed result changes
