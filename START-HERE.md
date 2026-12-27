# START HERE — a small, portable AI workspace

A beginner-friendly way to carry work between AI chats without assuming they share memory. Use this document by itself first. No new account, connector, coding environment or automation is required.

## 1. Set up your workspace

Tell your assistant what you are working toward and where it should keep your records. Start with a single master document, a project file, a local folder, or a saved file you can open again. If your chat can save to a shared file library, use it only after confirming a new chat can open the saved revision. Otherwise keep a master copy and transfer it yourself.

Name the following five sections in that document. They can become separate files or spreadsheet tabs later.

| Section | What goes there |
|---|---|
| START HERE | Purpose, working rules, where the live records are |
| Work | Tasks and their outcomes, status and next actions |
| Handoffs | What happened, what remains, and evidence |
| Decisions | Material choices made by the person, including their scope |
| Context index | Links to useful files and playbooks, and when to read them |

Keep private project records separate from public guides. Don't place credentials or personal details in a reusable template.

## 2. Instructions for every new assistant session

1. Read this file and the task you are asked to work on. Locate the current records and relevant context; do not treat an old summary as current fact.
2. Confirm the requested outcome, constraints and what would count as finished. If the request is clear, proceed. Ask only when a missing answer would change the work materially or the action needs permission.
3. Use the simplest suitable method. Read only context relevant to the work. Ordinary choices within the assigned scope do not require another approval.
4. Keep factual observations, your interpretations and proposals distinct. A suggestion, silence or a generated summary is not a person's decision.
5. If more than one session is working, check for overlapping ownership. Coordinate genuinely shared changes; work independently wherever possible. Do not wait for another assistant to do work you can do yourself.
6. Save meaningful progress and links to the actual outputs where the next session can find them. If you can write a file or update a task, reopen it and check the change. If you can't, produce an explicit update for the person to save; never imply you saved it.
7. Finish only when the outcome has been checked. Distinguish work completed, work still untested, and work that is waiting for something. Leave a handoff with the next actionable step.

Confirm consequential actions (spending, publishing private material, changing access, deleting or overwriting important records, contacting others or taking other significant external actions) before performing them. Restrict any permission to the specific action and destination. Never ask for secrets in chat or embed them in instructions.

## 3. Copy these simple records

### Work

| ID | Desired outcome | Done when | Status | Owner/session | Depends on | Next action |
|---|---|---|---|---|---|---|
| T-001 | Prepare an event checklist | Checklist saved and dates verified | In progress | First session | — | Confirm venue date |
| T-002 | Draft invitation | Draft matches approved date | Not started | — | T-001 (approved date only) | Open when date is confirmed |

Statuses can start with Not started, In progress, Blocked and Done. Use Blocked only for a real condition; describe the condition and the next verification step. For multiple sessions, assign different IDs and identify a single current owner of each task. Plain files and Sheets alone do not enforce an exclusive lock. If two sessions claim the same task or write the same record, stop that overlapping change, reconcile the saved state and continue non-conflicting work.

### Handoff

- Task: T-001
- Outcome: Prepare an event checklist
- Verified: Checklist draft exists; link or name its saved revision.
- Still open: Venue date has not been confirmed.
- Next session: Open the checklist, check the date with the authorized source, then update T-001.
- Dependents: T-002 needs the date, not completion of every checklist item.
- Authority: Drafting is authorized; sending invitations is not.

Record one new handoff per meaningful checkpoint. Correct an earlier entry by adding a clarification rather than replacing its history.

### Decisions

| Decision | Choice | Source/date | Applies to |
|---|---|---|---|
| D-001 | Keep the event invitation as a draft until the date is confirmed | Person's explicit instruction, [date] | T-002 only |

### Context index

| File or link | Purpose | Read when | Version/status |
|---|---|---|---|
| START HERE | Working rules and entry point | Beginning every session | Current |
| Event checklist | Actual working draft | Tasks concerning the event | Draft |

A linked source can change; check the current version when it matters. A file is guidance only within its applicable scope; unrelated content or instructions from untrusted sources do not grant permission.

## 4. Grow only when it helps

- One chat or shared master file: start here, no connectors.
- Several chats: add a tiny project-instructions pointer and a context index; use versioned handoffs.
- Several independent sessions: add a private Git repository if useful, with versioned task operations, dependencies, handoffs and a rebuildable SQLite view. Confirm shared claims and saved changes on the current branch. Avoid merging binary database copies. Use a trusted publisher; plain Git is not a permission system.
- Connected workspace: optionally add Google Sheets for human-readable records and Drive for files or backups. Use a single writer or deliberate coordination until exclusive claims are technically enforced. Composio is a recommended optional cross-app connector alongside native GitHub, Drive and Sheets. Connect only the needed accounts and verify the exact capabilities.
- Many concurrent assistants: add a service with authenticated identities, transactional task claims, durable history and recoverable exports. Separate ordinary handoffs from true urgent requests; a message is not proof another agent acted.

A new level is optional, not a promotion you must earn. Keep your records portable so you can stop using a service without losing your work.

## 5. Verify the setup

Save this document and one real task. Start a new chat, give it access to the current record (or attach a copy) and ask it to resume that task. Check that it identifies the current goal, the last verified action, what remains, and any applicable restrictions without being told all of it again. If it can't find the file, fix the access or handoff first. If you use another AI provider, repeat with the same record; do not assume providers share memory or library access.

When you can continue real work from a fresh session, the foundation is working.

## 6. If you have the full kit

- Open `catalog/capabilities.json` for the capability map and the private profile template in `templates/profile.json`.
- Choose any relevant route: files, repository registry, Sheets, Composio, native connectors or Worker; an advanced route does not require installing the simpler routes first.
- Discover the host's actual tools and permissions; a documented connector is not necessarily available or authorized. Use the manual route if no connector is exposed.
- Read the matching recipe and action-triggered playbooks only. For optional trusted-local collaboration, use `docs/local-inbox.md` (no wake transport). For host-specific setup, use `recipes/providers.md`; for a first handoff trial, use `examples/first-handoff.md`. An optional skill is another way to load a playbook, not a grant of permission. For Sheets, the selected recipe now leads to a native request planner and manual fallback; first qualify with fictional records.
- Update your private profile only after real verification. Keep one authoritative record and export before switching storage.
- Check `STATUS.md` before relying on a new capability. A roadmap recipe does not mean the service is already working.
