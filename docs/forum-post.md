# Forum post draft — feedback invitation

**Title:** A simple START HERE file for AI chats that need to pick up where another chat left off

I kept running into a problem with AI projects: the chat that did the work knew the history, but the next chat did not necessarily know the current task, decisions, evidence, or what it was actually allowed to do.

A pattern that helps is a tiny private workspace:

- START HERE: how to work on this project, where the real records live.
- Tasks: stable IDs, goal, done-when, status, dependencies and next action.
- Handoffs: what was actually done, what was verified, what is still open, and what the next session should do.
- Decisions: what the person decided and the scope of that decision.
- Context index: relevant documents, when to read them, and which version is current.

You can keep all of that in a single text file. When a chat finishes meaningful work, save an updated handoff and reopen the record. Give the current record to a fresh chat and see whether it can identify the actual next task without giving it the old conversation. If it cannot, fix the handoff or access before adding automation.

I put together a public starter kit that makes the idea a little more structured, with examples and a path for growing it only if needed:

1. Plain chat and manual file handoffs, no connector.
2. Private files or provider projects.
3. Optional Git-backed registry with a rebuildable SQLite view.
4. Optional Google Sheets and Drive, plus native connectors or Composio.
5. A candidate Worker and collaboration layer for more advanced cases.

These are options, not a required ladder. A private Git workspace does not need Sheets; you can also stay with the one-file approach forever. Keep private task records separate from the public template. Most importantly, plain files or spreadsheets are not an exclusive claim lock. If you're adding multiple independent writers, that needs separate coordination and real verification.

The starter kit is still an early project: local registry checks, synthetic connected GitHub and Sheets setup, and a fresh-context manual continuation exercise have been demonstrated. A locally tested Worker source candidate is included; independent cross-provider handoffs, remote permission enforcement and Cloudflare deployment remain unqualified. I would especially like to hear from people who've tested a fresh-chat handoff, moved their project context between AI providers, or ended up simplifying their setup after trying something bigger.

Starter kit: https://github.com/0utside1n-dev/start-here

---

Publication note: this is a draft only. Verify the public link and reconcile the status sentence with the current STATUS.md at posting time. Keep private records and actual account details out. Do not automatically post it.
