---
# Copyright 2026 Michalis Vasileiadis
# Copyright 2026 yangchenghan2515
# SPDX-License-Identifier: Apache-2.0 AND MIT
name: handover
description: Save session progress to a HANDOFF markdown, then start a fresh session that picks it up (Claude desktop app) or print the /pickup command that resumes it (terminal, Codex). Use before /clear, when context is getting heavy, when a context reminder says a handover is due, or when pausing work. Works for repo-scoped and non-repo sessions; for a non-repo session without a label it first offers 3–4 label suggestions. The next session loads the file with the pickup skill. 中文触发：交接、写交接、handover、上下文快满了、换个新会话接着做。
metadata:
  author: yangchenghan2515
  source: https://github.com/yangchenghan2515/claude-handover (based on vmihalis/claude-handover, MIT)
---

# handover

Produce a handover document for this Claude Code session so work can resume cleanly after `/clear` or in a new session.

## Language

Keep these tokens exactly as written, because `pickup` and later handovers match them: the title line's `# HANDOFF —`; the labels `_Scope:` and `loaded from:` and their values `repo:<name>` and `adhoc`; the section headers; the `Identity` field names and sub-keys (`Line:`, `Previous session:`, `Autonomous mode:`, `mode:`, `rules:`, `state:`, `Peers:`, `pending:`); and the values `on`, `off`, `child`, `other` and `none` (also as `- none`, `pending: none`, `state: none`). Write all other content of the file in the user's language. Example sentence shapes in the template, such as "Chose <X> over <Y> because <Z>", only show the shape. The parenthesized instruction lines under some sections are for you: do not copy them into the file. Everything outside the file also goes in the user's language: labels, questions and button texts, the new session's title, `prompt` and `background`, the lines you print, and messages to other sessions. The user's language is the language of the user's messages in this conversation; if the user has typed nothing here (a relay session where they only clicked buttons), use the language of the HANDOFF body this session was loaded from. The quoted texts below give the meaning; say them in the user's language.

## When to hand over

Hand over at a **seam**: a moment when all four are true.
- Every piece of work still in flight (subagent, background command, side session) writes its output to a file, and you can list that file in `Open threads / blockers`. A review in flight: note there that its re-review needs a new reviewer, since the successor cannot message this session's subagents. A brief that lets a subagent put its report in its final reply when it cannot write the file does not meet this: that reply reaches only this session. Wait for such a subagent to hand back and save its reply to the file yourself, or name it in `Open threads / blockers` as work the successor dispatches again.
- No subagent in flight still needs a message from this line. A subagent needs one when it waits for an answer, or when pending work will change its task: an unmerged review, an unfinished design revision, a user decision it depends on. A subagent that runs to its end without input does not block the seam. Wait until a blocking subagent hands back; past the threshold, name it in the reply and give no handover button yet. If the user asks for the handover anyway, hand over and write in `Open threads / blockers` what the subagent still needs; the user can relay it through this session (path A step 6).
- The results and decisions of the current stage are on disk (logs, decision tables, review reports).
- The next action fits in one sentence (the future `Next step`).

Offer the handover when the context is **≥ 40 %** and this turn is a seam. Take the percent from `mcp__ccd_session_mgmt__get_usage` where it exists; use the percent in the context reminder that this plugin's hook injects only where it does not (the hook guesses the window size). The offer: in the desktop app, a question and a "Hand over" button in `wrap_up`, without `blocked`; where there is no `wrap_up` (terminal, Codex), one line at the end of the reply, once per seam. Past **60 %**, also make the offer the first thing in your reply. The thresholds never stop work: keep dispatching what the plan needs, also in an autonomous mode (see **Autonomous modes**).

A new session can be started only on a turn that the user's own message started: on other turns the app or the auto-mode permission check refuses `start_session`. So invoke this skill only on such a turn; a click on the "Hand over" button is one. On any other turn, offer the button as above, write in the recap that a handover is due, and keep working. Side-question forks (`/btw`) and side sessions that report to a parent session ignore the thresholds; a successor that a handover started applies them as usual.

## Autonomous modes

Some users run a session in an **autonomous mode**: a standing mode the user opens with their own words, defined by a rules file of their own (for example an overnight mode in which Claude takes the default choice and logs it instead of asking). This skill does not define any such mode. It only carries an open mode over to the successor. A mode counts only when a rules file defines it and the user opened it for this session.

- **Buttons.** If the mode's rules forbid asking the user, that covers choices about the work. The handover, landing and archive buttons are session management: they ask nothing about the work and block nothing, so show them as usual.
- **Carrying it over.** Record the mode in `Identity` (see below). The successor verifies the user's opening words and continues the mode. This session takes no more decisions under the mode after the handover.

Without a rules file, `Autonomous mode` is `off` and nothing in this section applies.

## Where HANDOFF.md goes

Decide location by checking the session's working directory:

1. **Inside a git repo** (`git rev-parse --show-toplevel` succeeds): write to `<repo_root>/HANDOFF.md`. This keeps repo-scoped work next to the code.
   Exception: use rule 2 instead when either of these is true.
   - The task belongs to another project, not to this repo.
   - `<repo_root>/HANDOFF.md` already exists, and this session did not write it and was not loaded from it. It is another session's handover; `git status` often shows it as `?? HANDOFF.md`. Do not overwrite it.

2. **Not in a git repo** (home dir, ad-hoc session, etc.): write to `~/.claude/handovers/<slug>.md` where:
   - `<slug>` = user-supplied label from the invocation argument (e.g. `/handover memory-cleanup` → `memory-cleanup.md`), OR
   - `<slug>` = the label the user picks from your suggestions (see **Choosing the label**).
   - Create `~/.claude/handovers/` if it doesn't exist.
   - **Do not overwrite silently** in this dir — if a file with the same slug exists, append `-2`, `-3`, etc.

Always print the absolute path of the file you wrote.

## Choosing the label (ad-hoc sessions)

This step runs **before** writing the file, and **only** when BOTH are true:
- the file will go to `~/.claude/handovers/` (the session is **not** in a git repo, or an exception under rule 1 applies), AND
- the user did **not** pass an explicit label (they typed a bare `/handover`).

When both hold, do not write anything yet — first help the user name it:

1. **Analyze this session** and generate **3–4 candidate labels** that concisely
   capture what it was about. Each label:
   - 2–6 words, in the user's language or as kebab-case English
   - specific enough to tell this task apart from others — avoid generic labels
     like `task`, `session`, `work`, `notes`
   - no date suffix (uniqueness comes from the label itself)
2. **Let the user pick — adapt to your environment:**
   - **Claude Code (has `AskUserQuestion`)** → call it: `question` "Pick a label for this session",
     `header` "Label", `multiSelect` `false`, one option per candidate (`label` = the
     candidate, `description` = 5–10 words on what it emphasizes). The tool auto-adds
     **"Other"** for a custom label.
   - **Codex CLI / plain chat (no `AskUserQuestion`)** → print the candidates as a compact
     **numbered list**, best first marked "← recommended", one per line. Then **STOP and wait** —
     the user replies with a number, their own label, or "default" for the top one.
3. **Wait for the user's choice** (tool result, or a typed reply in Codex). It becomes `<slug>`:
   - Picked one of your candidates → use that label as-is.
   - Gave a custom label (via "Other" or plain text) → use their text.
4. Sanitize `<slug>` for the filesystem: replace spaces with `-`, strip characters
   that are not alphanumeric, `-`, `_`, or CJK. Then write
   `~/.claude/handovers/<slug>.md` and continue with **After writing**.

## Template

Write the file using these **exact section headers** — the `pickup` skill parses them:

```markdown
# HANDOFF — <short task label> (<YYYY-MM-DD HH:MM>)

_Scope: <`repo:<name>` or `adhoc` (non-repo session)>; loaded from: <absolute path of the HANDOFF this session was picked up from, or `none`>_

## Goal
<One sentence: what this session was trying to accomplish.>

## Status
<What's done, what's in progress, what's not started. Be specific. No generalities like "made progress on X".>

## Files touched
- `path/to/file.ext` — <one-line reason>
- ...
(For ad-hoc sessions, list files across repos with absolute paths. For repo sessions, prefer repo-relative paths.)

## Sources of truth
- `/absolute/path/to/log-or-result` § <heading, entry label, entry date, key or run id> — <which facts live there>
(Pointers only: where the next session reads numbers, configs and conclusions from. Always absolute paths, also in a repo session; `host:/path` for a remote file; the run id or URL for a run that lives only in a tracker. Nothing to point to → write `- none`.)

## Key decisions
- Chose <X> over <Y> because <Z>.
- ...

## Open threads / blockers
- <Unresolved question, failing test, external dependency, etc.>

## Next step
<The literal next action. One specific actionable sentence. Not a list.>

## Don't do
- <Dead end already ruled out or user correction — so the next session doesn't retry it.>

## To persist
- `<target file>` — <what to change> — cause: <what happened, in which session or handover>
(Write each item in full, its target path included — never "same as above", since items land and drop one at a time. No items → write `- none`.)

## Identity
- Line: <the name other sessions know this work by, e.g. `payments-refactor`>
- Previous session: `<this session's local_… id>` (<this session's title>)
- Autonomous mode: <`off`, or `on` — mode: <its name>; rules: `<absolute path of its rules file>`; opened by the user's words "<verbatim quote>" at <local time> in session `<local_… id>`; state: <what the successor continues, e.g. `<absolute path of the decision table>`, next number <N>, or `none`>>
- Peers:
  - `<local_… id>` <title> — <`child` or `other`> — pending: <what either side still owes, or `none`>
(Write this section whenever path A below is available. If the start then fails and path B applies, leave it: pickup uses it only in a session that this session started. No peers → write `- Peers: none`.)
```

`Identity` hands this session's role to the next session (path A). Fill it before writing the file:
- **Previous session**: the id from `mcp__ccd_session_mgmt__get_session` with `"self"`.
- **Autonomous mode** is `on` only when both hold: the user opened a mode that a rules file defines, for this session (or an earlier handover carried it over to this session); and the mode has not ended since by that rules file's own end rule. When in doubt, write `off`. Copy the user's opening words verbatim and the id of the session where they were said.
- **Peers** are the sessions this line still works with: not archived (check `isArchived` with `mcp__ccd_session_mgmt__get_session`; sessions the user started separately are not in the linked list), and either `pending` is not `none` or the line will contact it again. Candidates: `mcp__ccd_session_mgmt__list_sessions` with `{"linked": true}`, and the `from-session` attribute of the cross-session messages in this conversation (not `from`, which can be a socket path that changes with the process). Subagent hand-backs (`agent-message`) are not peers. `child` = a session this session started.

`Sources of truth` lists the files the next session must read before it reasons about results: experiment logs, result files, run ids, spec or premise tables. Give the absolute path, a locator and which facts it holds. Make the locator the smallest unit that holds the facts (one entry, not the whole log): these files are often too large to read whole. They may be files this session never touched.

- **Numbers stay in the source.** `Status` may quote figures to orient the reader, but the next session takes them from the files listed here, not from `Status`. A number kept in two places drifts.
- **A result that is in no file yet** exists only in this conversation, so a pointer cannot carry it. Write it as a `To persist` item: the target is the log it belongs in, and the item states the result in full (value, config, seed, n, what it was compared to).
- **Carry pointers forward.** When you re-read the HANDOFF this session was loaded from (see below), copy its pointers that the work still depends on.

`To persist` holds fixes, lessons and unlogged results that belong in a lasting file — a skill (SKILL.md, references, scripts, DEVLOG), CLAUDE.md / AGENTS.md, a memory file, a project rule file, an experiment log — and are **not written there yet**. The handover is the only place they exist, so they get their own section instead of being buried in `Key decisions` or `Open threads`. Name the target file; if your CLAUDE.md / AGENTS.md says where such knowledge goes, follow it; if unsure, add "(target to be decided)".

- **Carry forward from disk, not memory.** Before writing, re-read from disk the HANDOFF this session was loaded from (the `loaded from` path, and also, in a repo, the `HANDOFF.md` you are about to overwrite) and copy every item in its `To persist` that is still not landed, word for word, in whatever language it was written. Long sessions lose the list from context, so never copy it from memory. For an older file without this section, also take items it filed under other sections as skill/CLAUDE.md/memory improvement suggestions. Never summarize the list into "improvement suggestions pending" — the items themselves are what gets lost.
- **Drop an item only when it has landed** — its target file already contains it, whether this session wrote it or you confirmed it on disk — or the user declined it. Record each drop in `Status` as "landed: <item> → <file> (<commit>)" or "declined: <item>", so a dropped item is told apart from a lost one.

`Open threads / blockers` carries forward the same way: from that same re-read, copy every thread that is still unfinished, promises made to the user included. Drop one only when it is done, cancelled or handled by another session, and record the drop in `Status` as "closed: <thread> — <done | cancelled | moved to <session or file>>".

## Rules

1. **Secrets exclusion.** No credentials, tokens, API keys, `.env`/`.ssh`/wallet content in HANDOFF.md.
2. **Disk > chat.** The summary goes in the file, not in chat.
3. **Self-contained.** The next session has none of this conversation: name files, commands, and decisions in full, and spell out any term you coined. Bullets for lists, a full sentence where a reason matters. Specifics over generalities.
4. **Thin handovers are fine.** If little happened, write it anyway — a skeleton is more useful than nothing.
5. **Repo handovers overwrite `HANDOFF.md`** in place, but only a file this session wrote or was loaded from (see the exception under rule 1 in **Where HANDOFF.md goes**). Ad-hoc handovers never overwrite — they suffix on collision.
6. **Running work.** If background commands, subagents or side sessions are still running, list each one and the file its output goes to in `Open threads / blockers`. Their completion notices come back to this session, which no longer acts on them after a path-A handover, so the successor reads their output from disk. List this session's Monitors and scheduled wakeups there too (path A step 3 stops them).

## After writing: start the next session

Runs once the file is on disk. Pick the path by environment.

**A. Claude desktop app** — the `mcp__ccd_session__start_session` tool exists (if it is only listed as a deferred tool, load it with `ToolSearch` first). Start the next session yourself, so the user does not type `/clear` and `/pickup`. The new session takes over this session's identity: it tells the peers it is now the line, and this session stops acting.

1. Call `mcp__ccd_session__start_session`. The user's `/handover` is the request to start it.
   - `initiation`: `"user_asked"`. `context`: `"fresh"` — the HANDOFF file is the context; a fork would carry this whole conversation along.
   - `use_worktree`: `false` — the new session must work in this same folder. An uncommitted `HANDOFF.md` and uncommitted edits do not exist in a new worktree.
   - Do not set `model`, `effort`, `cwd` or `permission_mode`: the successor continues the same work, so it inherits this session's.
   - `title`: "【N+1】Relay: <short task label>", under 60 characters with the prefix — shorten the label if needed. The prefix numbers the sessions of one line: the first session is 【1】, its successor 【2】, the next 【3】. Take N from this session's title (`mcp__ccd_session_mgmt__get_session` with `"self"`): if the title starts with `【<digits>】`, N is those digits; otherwise N is 1. Write the prefix with these full-width brackets and Arabic digits in every language.
   - `prompt`: pick one of these three, whole, and write it in the user's language. Keep the backticks around the path.
     - Default: "Use the pickup skill (it may be listed as `handover:pickup`) to load the handover file `<absolute path>` (the same as the user typing /pickup <absolute path>), and take over this line's identity from its Identity section (pickup step 3). After loading, stop as pickup normally does and wait for the user."
     - Autonomous mode `on`: "Use the pickup skill (it may be listed as `handover:pickup`) to load the handover file `<absolute path>` (the same as the user typing /pickup <absolute path>), and take over this line's identity from its Identity section (pickup step 3). The previous session was in the autonomous mode <name>, rules file `<rules path>`; the user's opening words are in the Identity section. If you verify them, continue the mode, show the loading summary, then carry out Next step; if you cannot, stop and wait for the user."
     - The user asked to keep going in the new session (e.g. `/handover <label> continue`, "keep going after the handover"), with or without an autonomous mode: take the matching template above and replace its last sentence with "In the previous session the user asked to continue Next step in the new session; their words: "<their words>". Show the loading summary, then carry it out." This sentence is what makes pickup carry out `Next step` without waiting. A standalone trailing word meaning "continue" is that instruction, not part of the label; a label that merely contains such a word (`continue-tuning-runs`) is just a label.
   - `background` (the tool refuses fewer than 80 characters): the file's `Goal` sentence, then "This is a relay session started by a handover from the previous session. The full state (done, decisions, don't-do items, items to persist) is in the handover file `<absolute path>`; the file and the disk are the source of truth."
   - After the call succeeds: if this session's title does not start with `【<digits>】`, rename this session to "【1】<its current title>" with `mcp__ccd_session_mgmt__set_session_title` and `"self"`. If the app asks the user and they decline, or the call fails, go on without it.
2. Call `mcp__ccd_session_mgmt__detach_session` with the new session's id. A session started from this one is archived together with it and reports back to it; the successor has to outlive this session. If the call fails (it is refused when this session works in a git worktree), add this line under the output block: "The new session still hangs under this one: archiving this session would archive it too, so keep this session for now."
3. Detach the `child` peers too (only after step 1 succeeded: detach cannot be undone). Archiving this session also archives its side sessions that are idle, so a child the line still needs must leave first. A refused call (a fork or task chip the user placed, a shared worktree) is not an error; collect those names. Under the output block, list the sessions you detached in one line, so the user sees what left this session. Then stop this session's Monitors and scheduled wakeups with `TaskStop`; the successor sets them up again from `Open threads / blockers`.
4. If the file's `To persist` has items, prepare the landing offer (see **Offer to land `To persist` items**). Then decide whether to offer archiving; the landing offer does not depend on that decision. Do **not** offer archiving when any of these holds: step 2 or 3 left a session under this one; a peer still hangs under this session (a fork the user made from it, visible in `list_sessions {"linked": true}`); background work of this session is still running; or a side session of this session that is not a peer is still unfinished. In that case add under the output block: "Archiving this session would also archive: <names>. To keep one, use Detach to top level in the sidebar first." Otherwise offer it. If the user's instructions define a check to run before archiving (for example a confirmation sheet), run it first and print its result before the output block. If the check turns up fixes or lessons that `To persist` does not have yet, add them to the HANDOFF file, tell the new session in one message that you did, and include them in the landing offer. The offer is the `archive` action in the desktop app's `wrap_up`, or, where that action is unavailable, a reply button "Archive" and `mcp__ccd_session_mgmt__archive_session` with `"self"` after the user clicks it. Never archive before the user agrees.
5. Call `wrap_up`, then print output variant A as the closing message, and end the turn.
6. **After the handover this session does not act as the line.** It does not forward messages, start sessions or dispatch agents on its own.
   - A message from another session (a `cross-session-message`), other than an answer to your landing message (see **Offer to land `To persist` items**): reply to that sender once, in one line: "This line is now handled by "<new session title>" (<new session id>); please send to it instead." A second message from the same sender gets no reply. End the turn.
   - A notification or hand-back (a side session's turn ended, a task finished, a Monitor event, a subagent's `agent-message` report): no action and no reply, end the turn. A reply to a subagent would resume it.
   - A click on the landing button, or a reply that asks for it: land the items as **Offer to land `To persist` items** says, without the reminder below.
   - Any other message of the user's own here: do what they ask. First remind them once that the line now lives in the new session and that this context stops at the handover. When the work changes the line's state, send the new session one message saying what changed.

**Start refused by the app's session limit** (the error says how many sessions the app starts after each user message or lets work at once): do not retry.
- Call `start_session` again with `initiation: "own_initiative"` and the same `title`, `prompt`, `background`, `context` and `use_worktree`. It shows a card; nothing runs until the user clicks it. Print output variant B with this `Next` line: "click the card "<the new session's title>" (or, in a new session, /pickup <absolute path>)". A `/pickup` the user types loads the file but does not take over the identity.
- Until the successor runs, this session is still the line: write changes that arrive (a peer's new id, a result) into the HANDOFF file, and do not offer archiving. The landing offer still applies.
- When the app reports that the user started the card, rename this session as step 1 says, then continue from step 2 with the new session's id.

Use path B instead, plus one line giving the reason, when the start call is refused for another reason or fails, when the card call is refused too, when the user said not to start a session, or when you invoked this skill on your own and the user did not ask for a handover.

**B. Anywhere else** (Claude Code in a terminal, Codex CLI, plain chat) — print output variant B. The user runs `/clear` and `/pickup` themselves. `/clear` ends this conversation, so make the landing offer (next section) before the block.

## Offer to land `To persist` items

Carrying an item forward keeps it from getting lost, but nothing makes it land: without a question at the handover, it can pass from session to session unwritten. So whenever the file just written has items in `To persist`, inherited ones included, ask in the same turn. No items → skip this section.

- **List every item**, one line each: what to write, to which file, and the cause. For an item marked "(target to be decided)", propose a target. If the change was worded without reading the target file, say so. The list goes under the output block in variant A, and before the block in variant B. Show it once: if a pre-archive check already printed every item this way, do not repeat the list.
- **Offer the button.** In `wrap_up`, without `blocked`, the first button is "Land now"; "Archive" comes second, only when path A step 4 allows it. Where there is no `wrap_up` (terminal, Codex), end the list with one line: "Reply "land" to have these written now, before you run /clear."
- **Never land before the user agrees.** If they do not answer, nothing changes: the items stay in the file and the next session carries them.

When the user agrees (to all items, or to the ones they name), this session does the writing:

1. Re-read `To persist` in the HANDOFF file from disk; the next session may have changed the file since. Land only the agreed items that are still listed there, and check each target file first in case it already contains the item.
2. Write each item to its target file. The user's own rules for that kind of file still apply: if they ask to approve a diff first, show the diff and wait; the click does not replace that approval. If the target is in a git repo, commit only the files you changed for this, unless the user's instructions say not to commit. The next session works in the same folder: if a target already holds uncommitted edits that are not yours, leave it uncommitted and say so. Never commit the HANDOFF file.
3. In the HANDOFF file, remove each landed item from `To persist` (none left → `- none`) and record it in `Status` as "landed: <item> → <file> (<commit>)", or "(uncommitted)". An item the user declined, now or when shown its diff, is removed and recorded as "declined: <item>"; otherwise it would be carried and asked about again. If the next session has already handed over again, its handover file (in a repo, the overwritten `HANDOFF.md`) is not yours: leave it alone and only send the message in step 4.
4. If the next session already runs, send it one message: which items landed, in which files and commits, which were declined, and that it must not land them again or carry them on. If it answers that another session now handles the line, send the same message once to the session it names, and do not reply to the answer itself.
5. Report what landed and what did not. In path A, end that turn with the archive offer if step 4 allows it, but not while a start card still waits for the user's click. Do not repeat a pre-archive check that was already printed, unless something new needs the user's decision.

## Output to the user

End with exactly one of these blocks, followed only by the one-line notes path A asks for and, in variant A, the `To persist` list of the landing offer. The first word of each line (`HANDOFF written:`, `New session:`, `Autonomous mode:`, `Next:`) may stay in English; write the rest in the user's language. A pre-archive check from step 4 goes before the block, and so does the landing offer in variant B.

Variant A (a new session was started):

```
HANDOFF written: <absolute path>

New session: [<the new session's title>](#<new session id>) — loading the handover now.
Autonomous mode: <the new session continues <mode name> (to stop it, say so in the new session) | the new session does not continue <mode name>>
```
(Print the `Autonomous mode` line only when this session was in an autonomous mode at some point.)

Variant B (no session was started):

```
HANDOFF written: <absolute path>

Next: /clear, then /pickup <slug>
```

In Codex CLI, write `$pickup` instead of `/pickup`: Codex invokes skills with `$`.

Where `<slug>` is the ad-hoc filename without the `.md` extension. For repo handovers (written to `<repo_root>/HANDOFF.md`), `/pickup` with no argument works — the pickup skill auto-detects `./HANDOFF.md` from CWD.

The `pickup` skill does the reading, parsing, file re-reads (conditional on modification), and resumption from Next step — don't duplicate any of that guidance here.
