# Approach and ecosystem

| Candidate | Fit | Use |
|---|---|---|
| [AGENTS.md](https://agents.md/) | Standard agent entry file; not a registry or persistence guarantee | Adopt the convention; offer manual reading on hosts without automatic loading |
| [Agent Skills](https://agentskills.io/) | Portable on-demand procedural instructions for compatible assistants | Optional skill wrapper; manual playbook remains the source |
| [Model Context Protocol](https://modelcontextprotocol.io/) | Standard interface for connecting tools and context | Optional adapter; identity and authorization must be separately verified |
| [Composio Connect](https://docs.composio.dev/docs/composio-connect) | Cross-app tool discovery and authorized execution for supported hosts | Recommended optional connector; native and manual routes retained, no assumed account or write access |
| [GitHub Spec Kit](https://github.com/github/spec-kit) | Structured specification and implementation workflows | Complement this kit for code projects; do not force a coding workflow on ordinary chat |
| [Execution Stack Catalog](https://github.com/esc-builder/execution-stack-catalog) | Tool/service discovery and stack selection; not an installer | Link to its catalog and plan; qualify chosen tools before actual use |
| [Brief the Builder](https://github.com/esc-builder/brief-the-builder/blob/3993cd37ff9f11c5e495497586d2a720c25af006/PLAYBOOK.md) | Whole-product build-package and progress audit guidance | Public reference only; do not duplicate its package workflow or import files without checking rights |
| [Agentic Workspace Core](https://github.com/Daaaaave/agentic-workspace-core) | Repository-native shared agent instructions, skills and knowledge | Candidate for repo-based users; not evaluated for no-repo or live service installation |

- No single checked candidate covers a connector-free workspace, native Sheets registry and optional independently adopted transactional service as one portable setup.
  - Compose open conventions and focused tools; keep the shared record format independent of them.
  - The initial kit adapts the patterns of a prior context-first template kit: one authoritative rules file, small bootloaders, generated catalog, reusable modules and handoff fields.
  - It does not include the prior project's history or identity-bound files.
  - This is a new implementation of those patterns, not a full transplant.

- Links are public reference points, not installed packages.
  - Check actual licenses, versions, host support and current facts when importing or using code.
  - No third-party application code is distributed here.
