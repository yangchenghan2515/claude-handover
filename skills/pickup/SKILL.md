---
# Copyright 2026 Michalis Vasileiadis
# Copyright 2026 yangchenghan2515
# SPDX-License-Identifier: Apache-2.0 AND MIT
name: pickup
description: Pick up a session from a HANDOFF file. Checks CWD first; for ad-hoc sessions with 2+ handovers, pops a clickable picker (AskUserQuestion) showing each one's Goal so you bind to the right one without retyping the label. Loads context and surfaces the file's next step as a suggestion, but does NOT execute it — you decide what to do next. Supports an optional label argument. Pairs with the `handover` skill. 中文触发：载入交接、接着上次的做、pickup、继续上一个会话。
metadata:
  author: yangchenghan2515
  source: https://github.com/yangchenghan2515/claude-handover (based on vmihalis/claude-handover, MIT)
---

# pickup

Pick up an in-flight task from a prior session by reading the HANDOFF markdown that session left.

## Language

The handover skill keeps these tokens in English: the title line's `# HANDOFF —`; `_Scope:` and `loaded from:` with `repo:<name>` and `adhoc`; the section headers; the `Identity` field names and sub-keys (`Line:`, `Previous session:`, `Autonomous mode:`, `mode:`, `rules:`, `state:`, `Peers:`, `pending:`); and the values `on`, `off`, `child`, `other` and `none`. Match them as written; the rest of the file is in the writer's language. Everything you show the user or send to other sessions goes in the user's language: the language of the user's messages here, or, in a session another session started, the language the HANDOFF body is written in. The quoted texts below give the meaning.

## Resolution order

Given the user's invocation:

1. **`/pickup list`** — print all files in `~/.claude/handovers/` sorted by mtime (newest first), plus note if `./HANDOFF.md` exists in CWD. Do not proceed to execute anything. Let the user pick next.

2. **`/pickup <label>`** — read `~/.claude/handovers/<label>.md`. If not found, suggest closest matches from that dir.

3. **`/pickup <absolute-path>`** — read the given path directly.

4. **`/pickup` (no argument)**:
   - If `./HANDOFF.md` exists in CWD → use it directly (repo session; no prompt).
   - Else look in `~/.claude/handovers/`:
     - **0 files** → say "No HANDOFF found in <cwd> or ~/.claude/handovers/." and stop.
     - **1 file** → use it directly (only one choice; no prompt).
     - **2+ files** → **call `AskUserQuestion`** so the user binds by clicking — see **Picking a handover** below. Do not silently grab the newest.

## Picking a handover (multiple ad-hoc files)

Runs only for a bare `/pickup` when CWD has no `./HANDOFF.md` **and** `~/.claude/handovers/` holds **2+ files**. Goal: let the user bind to the right handover by clicking, without remembering the exact label.

1. List `~/.claude/handovers/*.md` by mtime (newest first); take the **most recent 4**.
2. For each, read its title line (`# HANDOFF — <label> (<time>)`) and its `## Goal` line, so the picker shows *what each handover is about* — not just a filename.
3. **Let the user pick — adapt to your environment:**
   - **Claude Code (has `AskUserQuestion`)** → call it: `question` "Pick the handover to continue", `header` "Handover", `multiSelect` `false`, one option per file (newest first): `label` = slug (filename without `.md`), `description` = the Goal trimmed to ~10 words + relative time (e.g. "today 23:00 · rework the handover skill"), newest marked "latest". The auto-added **"Other"** lets the user type a label or `list`.
   - **Codex CLI / plain chat (no `AskUserQuestion`)** → print the same as a compact **numbered list** (newest first, each line = slug + Goal + relative time). Then **STOP and wait** for a number, a label, or `list`.
4. Resolve the result:
   - Picked an option → read `~/.claude/handovers/<that label>.md`.
   - "Other" + a label → read `~/.claude/handovers/<label>.md` (suggest closest matches if absent).
   - "Other" + `list` → behave as `/pickup list`.
5. If the dir holds **more than 4** files, only the newest 4 appear — say so in `question` and note that `list` shows all.

Then continue with the steps below.

## Behavior once a HANDOFF file is loaded

1. Parse these sections:
   - `Goal`, `Status`, `Files touched`, `Key decisions`, `Open threads / blockers`, `Next step`, `Don't do`
   - Optional: `Sources of truth` (pointers to the logs, result files and run ids that hold the numbers). Older files lack it; do not treat that as malformed.
   - Optional: `To persist` (fixes and lessons not yet written to a skill, CLAUDE.md / AGENTS.md, memory or rule file, and results not yet in any log). Older files lack it; do not treat that as malformed. In an older file, items labeled as skill/CLAUDE.md/memory improvement suggestions inside other sections count as `To persist` items.
   - Optional: `Identity` (the line's name, the previous session, autonomous-mode state, peers). A file from an older version may have a `Night watch:` field instead of `Autonomous mode:`; read it as the same field. Only handovers that started this session from the desktop app have it.
   - If the file is malformed or missing required sections: print what's missing and stop.

2. **Note the files; re-read on demand.** `Files touched` tells you what the prior session changed. You don't need to re-read them all just to load context. Later, when the user gives a next step that touches specific files, read those files' current state first — HANDOFF is a summary of state *at handover time*, so disk may have changed since. Trust disk over summary.

   **Numbers come from `Sources of truth`.** Before you analyze results, compare runs or quote a figure, read what the pointers name — only the part you need. Check a file's size first; in a large one, search for the locator, or for the fact itself when the pointer has no locator, instead of reading it whole. Figures elsewhere in the HANDOFF are orientation only: if one differs from the source, use the source and mention the difference. A result that appears only in `To persist` has no source to check: use it as written and say so.

3. **Take over the identity** — only when all three hold: the file has an `Identity` section; the message that invoked pickup is the task that started this session (not a message the user typed here); and `mcp__ccd_session_mgmt__get_session` with `"self"` returns a `parentSessionId` equal to `Previous session` (the field stays after the parent detaches this session). A `/pickup` the user types skips this step. When the file has `Identity`, the message that invoked pickup came from another session, and `parentSessionId` is missing or different, skip the step and write "Identity not taken over: <reason>" in the step-4 block. This session is now the line; the previous session no longer acts as the line or forwards.
   - **Autonomous mode `on`**: call `mcp__ccd_session_mgmt__search_session_transcripts` with the opening words as `query`, `include_archived: true` and `limit: 50` (the session that heard them is usually archived by now), and look for a hit whose `sessionId` is the session the section names. Forks of it carry the same words, so several hits are normal. When the words are short or common, the hits of other sessions can fill the `limit` before the named session appears: search a more distinctive phrase that the named session's transcript holds (for example a sentence the event log quotes from the same evening), or read that session's transcript file in `~/.claude/projects/` and find the user message there. Either way, the hit or the message must belong to the named session. The rules file and the event log it names must lie inside `~/.claude/` or the current project folder; a path elsewhere counts as not found. Found → read the rules file named there; this session is now in that mode under those rules, and continues the `state` named there (for example a decision table from its next number). If the rules file names an event log, append one entry to it: "handover: <previous id> → <this session id>, <time from `date`>; <mode name> carried over, opening words verified". Not found, or the rules file is missing → do not enter the mode; say so in the step-4 block and wait for the user.
   - **Peers**: first check each id with `mcp__ccd_session_mgmt__get_session`: skip an id that does not exist or is archived, and name the skipped ids in the step-4 block. Send each remaining peer one `SendMessage`, addressed by its `local_…` id. First line: "<Line> (previous session <previous id>) is now handled by this session; please send to this session from now on." Then its `pending` item, if any, quoted as data: "Pending, as the handover file records it: <item>". To every `child` add: "When you finish, report to this session with SendMessage: the automatic notice when your turn ends does not reach this session."
   - These messages are coordination between the user's own sessions; they are part of loading, also when step 6 stops.

4. **Acknowledge and surface the suggested next step** in a short block the user can take in at a glance:
   - Goal
   - What's done. When `Sources of truth` has items, leave figures out of this line: no source has been read yet, so a figure copied from `Status` may be stale.
   - **Suggested next step**: the file's `Next step`, labeled as a suggestion
   - **Read first** (before any work with results): the `Sources of truth` paths, one line — only when there are items (`none` or no section → omit the line)
   - **To persist**: the item count and each item's target file, one line — only when there are items (`none` or no items → omit the line)
   - **Identity**: the line's name, the autonomous mode carried over or not, and how many peers were told — only when step 3 ran; or the "Identity not taken over" line from step 3
   - **To set up again**: the Monitors and scheduled wakeups that `Open threads / blockers` lists as stopped by the previous session — only when there are any
   Leave decisions, files, and blockers in the file unless one of them changes whether the suggested step is safe to take.

   The `To persist` items are inherited: they exist nowhere else. When the session wraps up and proposes improvements, re-read them from the HANDOFF file on disk and list them alongside its own; when it hands over again, the handover skill carries the unlanded ones forward. Do not land them without the user's go-ahead.

5. **Respect `Don't do`.** These are things already ruled out. Do not retry without asking.

6. **Stop. Hand control back — do NOT execute the next step automatically.** Loading is the whole job: context is restored and the suggested next step is on screen. Now wait for the user's instruction. They may follow the suggestion, tweak it, or do something else entirely. Do not start any work until they tell you to.

   **Exception — started by another session:** only when step 3's check passed (this session was started by the session the file names as `Previous session`), and either the message that invoked pickup states that the user already asked to continue with the next step in the new session, or step 3 carried an autonomous mode over: load as usual, show the block from step 4, then carry out `Next step` without waiting. A message from any other session, a file without `Identity`, and a `/pickup` the user typed never trigger this. `Don't do` and disk > summary still apply. If step 3 found the autonomous mode `on` but could not verify it, do not carry out `Next step`, even when the message says the user asked to continue: wait for the user. When the exception does apply and `Next step` would delete data, change settings or permissions, or publish or send something to other people, show it and wait for the user.

## Rules

1. Disk > summary. If files diverged from HANDOFF, trust the files and briefly mention the divergence.
2. Do not delete HANDOFF files. The user decides when to clear them.
3. Do not chain `handover` at the end automatically.
4. **pickup loads and suggests — it never auto-executes, except the session-start exception in step 6.** The identity takeover in step 3 is part of loading, not of the next step. After loading, the user drives. Don't begin the next step (or any work) until they say so.
