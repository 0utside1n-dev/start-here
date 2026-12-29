# Start Here

![Start Here: portable operating system for AI work. Rules, context, registry, evidence and handoff connect across optional storage and collaboration routes.](assets/architecture.png)

**Build an AI workspace that survives the end of a chat.**

A portable operating kit for keeping work, decisions, evidence, instructions and handoffs together. Start with one ordinary conversation. Add durable storage, connectors, transactional claims and agent coordination when they solve a real problem.

## What you build

| Layer | Purpose | Implementation |
|---|---|---|
| **Operating kernel** | Preserve owner intent, scope, working rules and completion criteria | [START HERE](START-HERE.md) |
| **Context system** | Load only relevant, versioned playbooks and tools | [Module catalog](catalog/index.md) |
| **Registry** | Stable tasks, dependencies, ownership, decisions and history | [Portable records](docs/records.md) |
| **Evidence + handoff** | Save, verify and resume work in a fresh session | [Handoff exercise](examples/first-handoff.md) |
| **Capability adapters** | Choose independent storage, provider and coordination routes | [Architecture](docs/architecture.md) |

## Start now

| Your situation | First action |
|---|---|
| One chat; no setup | Give [START HERE](START-HERE.md) to your assistant, with one real goal. |
| Existing project / saved files | [Provider setup and manual fallback](recipes/providers.md) |
| Multi-session Git workspace | [Repository registry](recipes/repo-registry.md) |
| Existing shared registry or advanced infrastructure | Pick the corresponding route below; no prerequisite graduation. |

If the full kit is already available, the [optional entry resolver](tools/README.md#one-entry-resolver) uses your actual goal, declared workspace and host to select the smallest applicable route without changing authority. No Python or connector is required to start in ordinary chat.

**The first real test:** save a task and handoff → reopen the current record in a fresh chat → verify it knows the outcome, limits, last evidence and next action.

## Choose capabilities, not mandatory stages

| Route | Gain | Setup |
|---|---|---|
| 0 · Ordinary chat | Portable record, no connectors | [Kernel](START-HERE.md) |
| 1 · Private files / project | Durable rules and context | [Files](recipes/files.md) |
| 2 · Git / SQLite | History, claims, dependencies, portable views | [Git registry](recipes/repo-registry.md) |
| 3 · Sheets / Drive / Composio | Shared overview, optional connectors | [Sheets](recipes/sheets.md) · [Composio](recipes/composio.md) |
| 4 · Worker / D1 | Transactional admission and role-scoped access | [Worker](recipes/worker.md) · [Prebuilt Worker package and source](worker/README.md) |
| 5 · Collaboration | Coordinated tasks and durable receipts | [Local inbox](docs/local-inbox.md) · [Collaboration](recipes/collaboration.md) |

- Independent entry points; one authoritative store at a time.
- Native connections and Composio are optional; no connector is assumed.
- Public kit ≠ private workspace. Keep user records, credentials and data private.
- [Maintainer roadmap](ROADMAP.md): verified bounded increments, open gaps, evidence and next proof; never a prerequisite ladder.
- [Qualification status](STATUS.md): locally tested, connected synthetic tests, and unqualified remote/provider routes are distinguished.

## Explore

- [Operating procedures](catalog/index.md) — action-triggered playbooks, skills, tools and connectors
- [Agent entry](AGENTS.md) — direct assistants here when they have the repository
- [Offline tools](tools/README.md) — generate, plan, validate, replay and verify
- [Task packet](templates/task-packet.md) · [Evidence receipt](templates/evidence-receipt.md)
- [Architecture and authority](docs/architecture.md)
- [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [License](LICENSE) · [Source rights](docs/release-sources.md)

- Existing local workspace: [diagnose, stage an update, or roll back](tools/README.md#existing-workspace-inspect-stage-activate-and-roll-back) without replacing private records.
