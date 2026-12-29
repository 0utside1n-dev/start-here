# Module catalog

- Source: capabilities.json; regenerate this view after changes.

| Module | Kind | Read when | Version |
|---|---|---|---|
| [Context discovery](../playbooks/context.md) | context | session_start, capability_change, tool_select | 0.4 |
| [Handoff](../playbooks/handoff.md) | playbook | session_start, checkpoint, finish, handoff | 0.2 |
| [Decisions and authorization](../playbooks/decisions.md) | playbook | decision, connect, install, publish, spend, deploy, migrate | 0.2 |
| [Save and verify](../playbooks/save-verify.md) | playbook | save, install, deploy, migrate, finish, claim | 0.2 |
| [Select a tool or integration](../playbooks/tool-discovery.md) | workflow | tool_select, connect, install, deploy | 0.2 |
| [Research and review](../playbooks/research-review.md) | playbook | research, review, publish | 0.2 |
| [Recovery](../playbooks/recovery.md) | playbook | install, deploy, migrate, revoke, recover | 0.3 |
| [Claims and collaboration](../playbooks/claims.md) | playbook | claim, handoff, collaborate | 0.2 |
| [Optional handoff skill wrapper](../skills/handoff/SKILL.md) | skill | skill_handoff | 0.1 |
| [Local planner and generator](../tools/README.md) | tool | generate, diagnose | 0.6 |
| [Google route outline](../recipes/sheets.md) | connector | connect | 0.1 |
| [Optional package discovery and vetting](../playbooks/tool-discovery.md) | plugin | plugin_select | 0.2 |
| [Worker interface and source candidate](../recipes/worker.md) | runtime | deploy, connect, claim | 0.1 |
| [Composio discovery, qualification and fallback](../recipes/composio.md) | connector | connect, tool_select, capability_change, revoke, recover | 0.1 |
| [Native GitHub route](../recipes/github.md) | connector | connect, tool_select, revoke | 0.1 |
| [Drive route](../recipes/sheets.md) | connector | connect, tool_select, revoke | 0.1 |
| [Sheets route](../recipes/sheets.md) | connector | connect, tool_select, revoke | 0.1 |
| [Git event registry and staged operations](../recipes/repo-registry.md) | workflow | session_start, claim, handoff, save, finish, migrate, recover, collaborate, install | 0.1 |
| [Git registry operation contract and SQLite view](../docs/git-registry.md) | tool | generate, diagnose, claim, save, recover | 0.4 |
| [Sheets registry install, export and restore](../docs/sheets-registry.md) | workflow | session_start, install, claim, handoff, save, finish, migrate, recover, generate, diagnose | 0.3 |
| [Provider adapters and manual continuation](../recipes/providers.md) | workflow | session_start, capability_change, tool_select, install, handoff | 0.2 |
| [Trusted Git-data publication through connector](../docs/github-connected-registry.md) | workflow | install, claim, save, recover, diagnose | 0.1 |
| [Trusted-local inbox and receipt ledger](../docs/local-inbox.md) | tool | collaborate, handoff, install, recover, diagnose | 0.1 |
| [Local Worker and D1 source candidate](../worker/README.md) | runtime | install, deploy, claim, save, recover, diagnose, migrate | 0.3 |
| [Session admission, work and closure](../playbooks/session-lifecycle.md) | playbook | session_start, claim, checkpoint, finish, recover | 0.2 |
| [Task design and decomposition](../playbooks/task-design.md) | playbook | task_design, decision, collaborate | 0.2 |
| [Context module lifecycle](../playbooks/module-lifecycle.md) | playbook | capability_change, module_change, install, revoke, diagnose | 0.3 |
| [Install and integration qualification](../playbooks/install-vetting.md) | playbook | install, plugin_select, deploy, connect, revoke | 0.2 |
| [Model selection and bounded delegation](../playbooks/model-delegation.md) | playbook | model_select, collaborate, delegate, review | 0.2 |
| [Task packet / checkpoint template](../templates/task-packet.md) | template | task_design, checkpoint, handoff | 0.2 |
| [Evidence receipt template](../templates/evidence-receipt.md) | template | research, review, save, finish | 0.2 |
