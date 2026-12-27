# Start Here

A portable AI workspace that grows with you. Work in one ordinary chat today; add shared records, tools and collaborators only when they help.

## Start in five minutes

1. Open [START HERE](START-HERE.md). It works by itself; no connector, shell or new account needed.
2. Give that file and one real task to your assistant. Agree where the private master record lives.
3. Save a handoff. Open a fresh chat with the current record and check that it can continue accurately. Try the [two-session exercise](examples/first-handoff.md).

If your assistant can read a repository, point it at [AGENTS.md](AGENTS.md). You can also download or copy START-HERE.md yourself; no GitHub account is needed just to read a public file.

## Choose the capabilities that fit

| Entry point | What you gain | Route |
|---|---|---|
| 0. Ordinary chat | One portable record and handoff | [START HERE](START-HERE.md) |
| 1. Shared files/project | Durable context across sessions | [Files](recipes/files.md) · [Provider adapters](recipes/providers.md) |
| 2. Repository-native registry | Git-backed tasks, claims, history, SQLite view | [Registry](recipes/repo-registry.md) · [GitHub](recipes/github.md) |
| 3. Connected workspace | Optional Sheets registry, Drive files, app workflows | [Sheets and Drive](recipes/sheets.md) · [Installer](docs/sheets-registry.md) · [Composio](recipes/composio.md) |
| 4. Worker | Authenticated, transactional shared registry | [Worker](recipes/worker.md) · [Local source candidate](worker/README.md) |
| 5. Collaboration | Distinct agents, delivery and coordination | [Collaboration](recipes/collaboration.md) · [Local inbox](docs/local-inbox.md) |

The numbers are examples, not gates. The repository route does not require Google or Composio. For connected workflows, the recommended choices are [Composio](recipes/composio.md) and the native GitHub, Drive and Sheets connections; qualify the exact actions and connect only what you need. A Worker can be adopted without Sheets or GitHub. Pick one authoritative storage route and add optional capabilities. Read [current status](STATUS.md) first: early preview, not all routes implemented or independently tested.

## What's in the kit

- [Capability catalog](catalog/capabilities.json): true dependencies, action triggers, modules and recipes.
- [Playbooks](catalog/index.md): reusable procedures; one source for human, agent and skill routes.
- [Profile](templates/profile.json): private install state; permissions and evidence stay distinct.
- [Record format](docs/records.md) and [worked example](examples/event.json): portable tasks, decisions, context and handoffs.
- [Local helper](tools/README.md): inspect, plan, validate and create a new folder without contacting external services.
- [Forum post draft](docs/forum-post.md): a short shareable explanation.
- [Compatibility and reuse](docs/approach.md): links to relevant open standards and complementary tools.

## Private data belongs in your workspace

The public kit contains only generic instructions and synthetic examples. Use your own private folder or repository. Never commit or paste credentials. Don't connect, install, publish, grant access or spend money just because a recipe suggests doing so.

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [License](LICENSE)
