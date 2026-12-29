# Module catalog

- Source: capabilities.json; regenerate this view after changes.

- Maintained MIT-licensed kit guidance; candidate status is a navigation lead, not adoption, installation or permission.
- Source identity is the path plus version and content pin in the installed index. Private owner decisions and current access remain separate.

| Module | Kind | Read when | Version | Source status | Fallback |
|---|---|---|---|---|---|
| [Context discovery](../playbooks/context.md) | context | session_start, capability_change, tool_select | 0.5 | documented | Standalone kernel and current owner record |
| [Handoff](../playbooks/handoff.md) | playbook | session_start, checkpoint, finish, handoff | 0.2 | documented | Manual handoff in the current private master |
| [Decisions and authorization](../playbooks/decisions.md) | playbook | decision, connect, install, publish, spend, deploy, migrate, module_change, revoke, recover | 0.3 | documented | Exact current owner words and scoped decision record |
| [Save and verify](../playbooks/save-verify.md) | playbook | save, install, deploy, migrate, finish, claim | 0.2 | documented | Owner saves and confirms the exact revision |
| [Select a tool or integration](../playbooks/tool-discovery.md) | workflow | tool_select, connect, install, deploy | 0.2 | documented | Manual operation or explicit unavailable route |
| [Research and review](../playbooks/research-review.md) | playbook | research, review, publish | 0.3 | documented | Direct primary sources and bounded evidence |
| [Recovery](../playbooks/recovery.md) | playbook | install, deploy, migrate, revoke, recover | 0.3 | documented | Retain current master and verify private restore source |
| [Claims and collaboration](../playbooks/claims.md) | playbook | claim, handoff, collaborate | 0.2 | documented | Designated single writer and explicit task owners |
| [Optional handoff skill wrapper](../skills/handoff/SKILL.md) | skill | skill_handoff | 0.1 | documented | Use the ordinary handoff playbook without a skill |
| [Local planner and generator](../tools/README.md) | tool | generate, diagnose | 0.8 | documented | Standalone kernel and manual records |
| [Google route outline](../recipes/sheets.md) | connector | connect | 0.1 | candidate | Manual copy/import; no assumed connector |
| [Optional package discovery and vetting](../playbooks/tool-discovery.md) | plugin | plugin_select | 0.2 | candidate | Use existing tools or manual workflow; do not enable automatically |
| [Worker interface and source candidate](../recipes/worker.md) | runtime | deploy, connect, claim | 0.2 | candidate | Use declared existing store or documented manual proposal |
| [Composio discovery, qualification and fallback](../recipes/composio.md) | connector | connect, tool_select, capability_change, revoke, recover | 0.1 | documented | Native scoped connector or manual route |
| [Native GitHub route](../recipes/github.md) | connector | connect, tool_select, revoke | 0.1 | documented | Authorized Git publisher or manually staged proposal |
| [Drive route](../recipes/sheets.md) | connector | connect, tool_select, revoke | 0.1 | documented | Approved native storage or manual transfer |
| [Sheets route](../recipes/sheets.md) | connector | connect, tool_select, revoke | 0.1 | documented | Native manual import/export and single writer |
| [Git event registry and staged operations](../recipes/repo-registry.md) | workflow | session_start, claim, handoff, save, finish, migrate, recover, collaborate, install | 0.2 | documented | Manual staged event for designated publisher |
| [Git registry operation contract and SQLite view](../docs/git-registry.md) | tool | generate, diagnose, claim, save, recover | 0.5 | documented | Verified portable export and manual staged event |
| [Sheets registry install, export and restore](../docs/sheets-registry.md) | workflow | session_start, install, claim, handoff, save, finish, migrate, recover, generate, diagnose | 0.3 | documented | Manual import/export with actual readback |
| [Provider adapters and manual continuation](../recipes/providers.md) | workflow | session_start, capability_change, tool_select, install, handoff | 0.3 | documented | Standalone kernel and manually supplied current record |
| [Trusted Git-data publication through connector](../docs/github-connected-registry.md) | workflow | install, claim, save, recover, diagnose | 0.1 | documented | Trusted Git publisher or retain unsaved proposal |
| [Trusted-local inbox and receipt ledger](../docs/local-inbox.md) | tool | collaborate, handoff, install, recover, diagnose | 0.1 | documented | Manual handoff and receiver receipt; no wake implied |
| [Opt-in authenticated loopback inbox transport](../docs/inbox-http.md) | tool | collaborate, handoff, install, recover, diagnose, connect, revoke | 0.1 | documented | Trusted-local ledger or manual handoff; no network or wake authority implied |
| [Prebuilt Worker and D1 synthetic-tested candidate](../worker/README.md) | runtime | install, deploy, claim, save, recover, diagnose, migrate | 0.3 | candidate | Keep existing authoritative store; candidate only |
| [Session admission, work and closure](../playbooks/session-lifecycle.md) | playbook | session_start, claim, checkpoint, finish, recover | 0.2 | documented | Standalone kernel and current claim record |
| [Task design and decomposition](../playbooks/task-design.md) | playbook | task_design, decision, collaborate | 0.2 | documented | Explicit outcome, scope, done-when and dependencies |
| [Context module lifecycle](../playbooks/module-lifecycle.md) | playbook | capability_change, module_change, install, revoke, diagnose | 0.3 | documented | Manual pinned revision comparison and owner overlay |
| [Install and integration qualification](../playbooks/install-vetting.md) | playbook | install, plugin_select, deploy, connect, revoke | 0.2 | documented | Retain current qualified route; inspect exact artifact |
| [Model selection and bounded delegation](../playbooks/model-delegation.md) | playbook | model_select, collaborate, delegate, review | 0.2 | documented | Main agent owns work; manual bounded handoff |
| [Task packet / checkpoint template](../templates/task-packet.md) | template | task_design, checkpoint, handoff | 0.2 | documented | Standalone kernel record fields |
| [Evidence receipt template](../templates/evidence-receipt.md) | template | research, review, save, finish | 0.2 | documented | Compact expected/actual evidence in existing record |
