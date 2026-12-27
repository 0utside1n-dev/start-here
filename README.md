# Start Here

A portable AI workspace that grows with you. Work in one ordinary chat today; add shared records, tools and collaborators only when they help.

## Start in five minutes

1. Open [START HERE](START-HERE.md). It works by itself; no connector, shell or new account needed.
2. Give that file and one real task to your assistant. Agree where the private master record lives.
3. Save a handoff. Open a fresh chat with the current record and check that it can continue accurately.

If your assistant can read a repository, point it at [AGENTS.md](AGENTS.md). You can also download or copy START-HERE.md yourself; no GitHub account is needed just to read a public file.

## Choose the capabilities that fit

| Entry point | What you gain | Route |
|---|---|---|
| 0. Ordinary chat | One portable record and handoff | [START HERE](START-HERE.md) |
| 1. Shared files/project | Durable context across sessions | [Files](recipes/files.md) |
| 2. Sheets | Private registry, dependencies and history | [Sheets](recipes/sheets.md) |
| 3. GitHub | Versioned instructions and work | [GitHub](recipes/github.md) |
| 4. Worker | Authenticated, transactional shared registry | [Worker](recipes/worker.md) |
| 5. Collaboration | Distinct agents, delivery and coordination | [Collaboration](recipes/collaboration.md) |

The numbers are examples, not gates. A Worker can be adopted without Sheets or GitHub. Pick one authoritative storage route and add optional capabilities. Read [current status](STATUS.md) first: early preview, not all routes implemented or independently tested.

## What's in the kit

- [Capability catalog](catalog/capabilities.json): true dependencies, action triggers, modules and recipes.
- [Playbooks](catalog/index.md): reusable procedures; one source for human, agent and skill routes.
- [Profile](templates/profile.json): private install state; permissions and evidence stay distinct.
- [Record format](docs/records.md) and [worked example](examples/event.json): portable tasks, decisions, context and handoffs.
- [Local helper](tools/README.md): inspect, plan, validate and create a new folder without contacting external services.
- [Compatibility and reuse](docs/approach.md): links to relevant open standards and complementary tools.

## Private data belongs in your workspace

The public kit contains only generic instructions and synthetic examples. Use your own private folder or repository. Never commit or paste credentials. Don't connect, install, publish, grant access or spend money just because a recipe suggests doing so.

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [License](LICENSE)
