# Provider adapters — choose one, or use none

- These are documented setup routes, not installed connectors or proof that a particular account can use them.
  - The portable record remains the source of truth.
  - You can start directly with a private local file, Git registry, Sheets, or a compatible Worker; a provider project is optional, not a prerequisite.

## Before connecting anything

1. Read [START HERE](../START-HERE.md), [current status](../STATUS.md) and the chosen storage recipe.
   - Locate the existing private master record and current revision before creating anything.
2. Discover the actual host: does it support projects, saved files, file reads/writes, a shell, Git or connected apps?
   - Inspect actual permissions and destination; do not infer access from a product name, documentation, another session, or a successful read.
   - No new account, connector, paid plan, install or grant is needed for the manual path.
   - An offline reference bundle can document a route without including its executable package. Compare the current host, redacted account identity, target, route and scope against the exact versioned receipt; see [offline helper](../tools/README.md). Old connection evidence is not permission.
3. Keep project-specific rules in one private START-HERE.md. A provider instruction is a short pointer, not a second rules system.
   - Keep records and decisions outside the reusable public kit.
4. Confirm privacy and scope before putting a private record into any provider's project, file library or connector.
   - Check actual sharing and retention settings.
   - Never put credentials in the record or project instructions.
5. Use the smallest workable route.
   - Apply within the person's chosen scope; ask only for a missing material choice or required authorization.
   - Keep one authoritative record and one writer until coordinated publication or transactional admission is verified.

## Ordinary chat / manual handoff (any provider)

- Copy or attach [START HERE](../START-HERE.md) and the latest private master record into the first chat.
- Ask the assistant to work on a real task, record evidence and return an updated handoff.
  - If it cannot write to the selected destination, the assistant supplies a proposed update; the person saves the revision in the chosen private location and confirms it.
- In a new chat, attach only START HERE and the current record, or provide a verified accessible reference.
  - Resume a task using its stable ID.
  - Do not send the prior conversation as a substitute for the durable record.
- Use the [first-use exercise](../examples/first-handoff.md) to verify the process.
  - No project, application integration, automation, or special provider is needed.

## ChatGPT Projects

- If Projects is visible and appropriate in the actual account, use a new private project or an existing one the person selects.
  - Check workspace policies and sharing; do not share by default.
- Add the private START-HERE.md and latest record/export as project sources.
  - Use the short generic entry pointer below in Project settings → Instructions, if available.
  - Project instructions apply to chats in that project; they do not automatically establish access to another project, drive, or file.
- For ordinary chat responses intended for reuse, the response menu may offer **Add to project sources**.
  - This creates a source; it is not proof of replacing your existing master record.
  - Whether using this action or uploading a versioned record, reopen the saved item and compare its content before treating it as current.
- When using external records, attach or reference the exact authorized current file.
  - Optional connected apps have their own access checks.
  - Use native tools or [Composio](composio.md) only where an actual need exists and the relevant action is exposed.
- In a genuinely new project chat, verify retrieval of the latest revision, task, evidence, restriction and next action.
  - If several sources have similar names, distinguish the saved revision by content and a version marker, not filename alone.

- Official source: [Projects in ChatGPT](https://help.openai.com/en/articles/10169521-projects-in-chatgpt), sections "Add context to guide responses", "Add project instructions", "Save a chat response to your project" and "Use connected apps in projects".

## ChatGPT Library or Space

- Where the host exposes a saved-file library, reuse the current private record from that library.
  - The current OpenAI guide describes both Library and Space; labels and availability depend on account and workspace.
- Attach the particular saved file to a new chat (for example, **Add from library** where present).
  - If you only have a file preview or reference and no verified attachment/read or save capability, explicitly download and attach the intended revision instead.
- An eligible file may be saved in the library separately from its chat. A visible or generated file is not automatically the current authoritative copy.
  - Compare its contents and version after saving, keep previous versions, and do not assume a file exists merely because a response says it does.
- Never treat a personal library as an inter-provider or multi-writer synchronization service.
  - If a second host needs the record, deliberately transfer or connect to the chosen private destination and verify there.

- Official source: [Using Library to manage files in ChatGPT](https://help.openai.com/en/articles/20001052-using-library-to-manage-files-in-chatgpt), sections "Availability", "Add a saved file to a chat", "Download files" and "Save files and manage storage".

### Native Library record route — bounded observed evidence

- Capability: `host.library.chatgpt`, native file operations; optional, independent of a provider project.
- If your current host exposes actual private Library read/create/replace operations:
  1. Select one private synthetic or user-authorized record; save and reopen its complete content and current native version.
  2. For a continuation, give a genuinely fresh reader only the authorized reference. Have it identify the exact revision, prior receipt, dependency and scope, then draft or propose a next handoff.
  3. The designated writer checks the expected current version before replacing the same record. If the version changed, reconcile rather than overwriting. Preserve earlier records and verify the returned current text.
  4. Record completion only after the intended effect and save/readback. Reopen the terminal record from a fresh reader; no transfer or send is implied.
- Actual bounded test: one fictional private file, native versions 0–3, complete returned-text readbacks, two separately invoked fresh-context helpers using only the record reference. The first helper drafted, the designated writer saved and reopened, the second confirmed the terminal draft and restriction. No ordinary external chat UI, arbitrary account access, separate provider, real collaboration or live effect verified.
- If a native file action is unavailable, use the existing manual attachment/save route; do not assume a Library link alone confers access.

## Claude Projects

- For a classic project available in the current account, choose the intended private project; confirm project type, visibility and project-knowledge access rather than assuming all Claude surfaces behave alike.
  - No automatic conversion or enablement is required.
- Add private START-HERE.md and the current record/export to project knowledge.
  - Put the short entry pointer below in the project instructions if the feature is exposed.
- A new project chat may use that knowledge, but an earlier chat transcript or a response generated there is not the durable current task record.
  - Save the intended revision to the chosen master, then update or upload the specific current copy to project knowledge if supported.
  - If it cannot be saved automatically, keep the manual file handoff.
- Start another chat, inspect the retrieved revision and repeat the [first-use exercise](../examples/first-handoff.md).
  - No assumption is made that Claude and ChatGPT share file libraries or project access.

- Official sources: [How can I create and manage projects?](https://support.claude.com/en/articles/9519177-how-can-i-create-and-manage-projects), sections "Add content to project knowledge" and "Add project instructions to your project knowledge base"; [What are projects?](https://support.claude.com/en/articles/9517075-what-are-projects), sections on version differences and project knowledge.

## Codex or a repository-aware agent

- Only use the intended private checkout/directory. An ordinary chat with a repository search tool is not thereby a repository writer.
- The local generator creates a private folder from the [local-file route](files.md) or the [Git registry route](repo-registry.md), including the appropriate AGENTS.md, START-HERE.md and profile.json.
  - The local-folder route uses records.json; the Git route uses the current canonical branch and registry replay.
  - Do not point private workspace instructions back at the public kit as a write destination.
- Codex as documented discovers AGENTS.md instructions along the repository path toward its working directory.
  - Check that the current session actually has the intended checkout, reads the relevant rules and record, and accounts for any more-specific instructions.
  - Other repository-aware assistants might need an explicit instruction to open AGENTS.md; direct model API calls do not discover it automatically.
- Follow the chosen private storage procedure.
  - For a local file, read and update only the selected destination; for a Git registry, stage events and use validated publication as described in the Git recipe. A capability to read or edit local files is not authority to push, deploy, publish, or connect a new account.
- Reopen from a separate session on the actual current revision.
  - For the repository route, check canonical state, not merely a local cached copy.
  - If execution or a safe publisher is missing, prepare the staged operation for the designated writer and report it as not yet published.

- Official source: [Codex Prompting Guide — Using AGENTS.md](https://developers.openai.com/cookbook/examples/codex/codex_prompting_guide), section "Using AGENTS.md".

## Minimal provider pointer

- For a project file or instructions field, adapt this to the chosen private workspace.
  - Existing local-file and repository templates already provide the corresponding AGENTS.md pointers.

    - Read current private START-HERE.md and authoritative record/export.
    - Read current task, decisions, applicable context and latest handoff.
    - Confirm owner outcome, actual authority and verified claim.
    - Work within scope; save, reopen, leave a durable handoff.
    - Missing current record or safe writer: hold affected write; continue
      unaffected work with explicit unsaved status.
    - Prior chats, project files and exposed capabilities are not grants.
    - Do not assume another provider shares the current context.

- Keep only one private authoritative START HERE.
  - If your host cannot persist instructions, provide it in the current chat.
  - If the record is a Git registry, use the repository-installed entry pointer rather than flattening the event log into editable files.

## Verify and record the actual host capability

- Use a synthetic record first when qualifying a new integration, then repeat on one permitted real task.
  - Verify in a fresh session, not just the original chat.
  - Use a genuinely different provider for a cross-provider test and report which route was used.
- Capture host and interface; selected storage and private target label (never credentials); observed read action and record revision; saved/reopened revision or explicit "manual copy, person saved"; receipt of the second session's retrieved task, evidence, restriction and next action; any errors/fallback; and the remaining unverified actions.
- A project/library reading the exact saved record in a second chat qualifies retrieval only.
  - Writing and exclusive admission, external connector permissions, distinct-account denial, and cross-provider continuity require separate evidence.
  - Record only the demonstrated capability in the profile; don't mark everything verified.
- If the host no longer retrieves the record, treat it as unavailable, preserve the master, look for the actual cause, and use the manual attachment or another authorized route.
  - Don't create conflicting copies of the master, automatically connect another account, or start a second writer.
- If a user elects an advanced route, open its recipe directly.
  - The adapter does not gate [Git registry](repo-registry.md), [Sheets](sheets.md), or [Worker](worker.md).

- Documentation inspected 2026-12-27.
  - Labels, supported plan/account combinations and controls may change.
  - This guide has not itself executed any of these provider-project UI routes; the user's actual creation, save, readback, fresh-session uptake and cross-provider test remain separate acceptance steps.
