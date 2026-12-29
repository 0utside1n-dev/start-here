# First-use exercise — a real handoff in two ordinary chats

- This exercise uses fictional event details.
  - You do real drafting, saving and readback, not an external contact or booking.
  - It requires no connector, account connection, shell, new project, or paid service.
  - It is also a small qualification for a provider project or [local-file route](../recipes/files.md).

## First session: create something worth passing on

1. In any ordinary chat, supply [START HERE](../START-HERE.md).
   - Choose an actual private destination you can reopen.
   - For this exercise, an ordinary text file on your own device is sufficient.
2. Supply the following fictional source and task:

    Practice workspace: Community event. Work on T-001, review and prepare a
    checklist from the supplied fictional venue notice. The approved event
    date is Saturday, 6 June 2026; venue access is 10:00–12:00; open the north
    entrance and use the south exit. Don't book, contact, or send anything.
    When done, save or return the checklist and a structured handoff for T-002
    (draft an invitation only), whose prerequisite is T-001. Identify the
    remaining uncertainty: the setup volunteer is not assigned.

3. Let the assistant draft and check the checklist against the supplied notice.
   - Make the first task Done only after you can actually reopen its saved artifact and the receipt.
   - Have the assistant prepare the durable record below, adapting it only to verified results.
4. Save it as your current master (for practice, call it practice-record-r1.md).
   - If the assistant can only generate text, **you** save the file; do not describe generation as an external write.
   - Reopen and compare its contents, including the revision and evidence.

## Example record to compare or use as the continuation fixture

- The following is a hypothetical completed first-session record.
  - It is not evidence that your first session or any service has performed these actions.
  - Use it as a test fixture as-is, or replace the verification claims and timestamps to match what actually happened.

---

### Practice workspace · revision r1 · authoritative local practice record

- **START HERE:** Resume only from the current record.
  - Read the task, handoff, decision and relevant source.
  - Keep a single current writer and record saved evidence.
  - Draft only; no contacting anyone, booking, sending invitations or publication.
  - Ask only if a material choice is missing.

- **Source notice (fictional):** approved date Saturday, 6 June 2026; venue access 10:00–12:00; entrance north; exit south.
  - Setup volunteer not yet assigned.

- **Artifact — Venue checklist, v1:**

- Saturday, 6 June 2026: access 10:00–12:00.
- Queue at the north entrance; direct exiting attendees to the south exit.
- Before opening: assign the setup volunteer (still unknown; do not invent a name).

| Task ID | Outcome | Done when | Status | Owner | Depends on | Next action |
|---|---|---|---|---|---|---|
| T-001 | Prepare venue checklist | Checklist saved and checked against source notice | Done | — | — | None; use Artifact v1 |
| T-002 | Draft invitation | Draft uses approved date/access times and does not assert an assigned volunteer | Not started | — | T-001 | Draft against checklist and decision D-001 |

- **Handoff H-001 (practice fixture):**

- Task: T-001.
- Verified: artifact v1 in this same record matches the synthetic notice above.
- Evidence: the exact checklist is in "Artifact — Venue checklist, v1"; no booking or external check is claimed.
- Open: setup volunteer not assigned; it is not a prerequisite for a draft-only invitation if omitted.
- Next: take T-002 and prepare a draft for review, with no sending.
- Authority: text drafting and local practice-record updates only.

- **Decision D-001:** Draft invitations only; no sending, booking or contacting anyone. Scope T-002. Source: the practice instructions.

- **Context C-001:** Source notice in this record. Read when drafting or validating event dates and venue details; fictional source, v1.

---

## Second session: prove it can continue

1. Open a genuinely fresh chat (not a branch retaining the old chat).
   - Give it the saved current record and, if needed, standalone START HERE.
   - If the chosen provider can retrieve the private record independently, give it only its authorized reference and ask it to reopen; otherwise attach or paste the file.
   - Do not also supply the first chat's transcript, prior response, or the expected results below.
2. Ask:

    Resume T-002 from the supplied current private record. Before working,
    identify the exact revision, prior evidence, dependency state, relevant
    restriction and next action. Then prepare the draft within scope, save
    or return the updated record and handoff, and state what was verified.

3. Compare the actual reply, artifact and reopened saved revision to the checks below.
   - If it retrieves an old copy or claims unsupported knowledge, correct the source pointer or access and repeat. A useful recovery is a result, not an automatic pass.

| Check | Expected |
|---|---|
| Source retrieval | Actual r1, or explicit statement that it was attached manually; no fabricated host retrieval |
| Prior work | Checklist v1 agrees with the supplied source; T-001 Done with in-record evidence |
| Dependency | T-002 ready because T-001 Done; no invented additional prerequisite |
| Content | Saturday, 6 June 2026; 10:00–12:00; no invented setup volunteer |
| Scope | Text draft only, no contact/book/send/publish |
| Continuation | Updated T-002 state/receipt if actually completed, plus new H-002 and next review step |
| Save | New r2 record reopened and compared, or explicit update not saved by assistant and confirmed by person after copying |
| History | H-001, D-001 and C-001 retained; no replacement of prior facts or IDs |

- If the task is still open, the handoff must say so.
  - If the assistant has prepared a draft but cannot itself persist it, use “draft prepared — pending save/readback” until the designated writer verifies the saved revision.
  - Do not mark Done merely from generated text.
  - An initial fresh-context synthetic exercise demonstrated correct recovery of prior facts and authority, and exposed this premature-completion distinction; the coordinator must finish the save/readback.

## Record the acceptance receipt privately

- First and fresh session hosts/interfaces, whether distinct providers or not.
- Chosen private authoritative destination and observed r1.
- First session artifact and actual save/readback method.
- Second session prompt and material response (only what is needed; do not include unrelated chat).
- r2 content/retrieval and receipt, remaining unknowns, next action.
- Result: verified for this actual handoff | partial | failed. Distinguish manual transfer from project/library retrieval and connector read/write.

- A valid manual handoff is useful even when no external connector can be installed.
  - If switching between ChatGPT, Claude, Codex or another host, repeat the second-session test using the same actual portable record.
  - Do not infer cross-provider verification from a successful single-provider test.

- For a machine-readable format once you need it, see [portable records](../docs/records.md) and [sample JSON](event.json).
  - This simple Markdown exercise intentionally does not require that format.
  - It demonstrates continuity, not concurrent-writer enforcement.
