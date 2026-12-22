# claude-handover

**English** | [简体中文](README.zh-CN.md)

[![Claude Code Plugin](https://img.shields.io/badge/Claude_Code-Plugin-6f42c1)](https://github.com/yangchenghan2515/claude-handover)
[![Codex CLI](https://img.shields.io/badge/Codex_CLI-Compatible-0969da)](#codex-cli)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

> **Seamless, one-click session handoff and continuity for Claude Code & Codex CLI.**  
> Move a heavy, long-running AI coding session into a fresh context window before auto-compact degrades quality — without losing your goal, decisions, dead ends, or source-of-truth results. **In the Claude desktop app, you don't even have to type `/handover` or `/pickup` — just click one button.** Before the old session is archived, an optional [**confirmation card**](#confirmation-card-before-archiving) can show what is unfinished and what still needs your decision.

---

## Why `claude-handover`?

Long coding and research sessions degrade as the context window fills up. Waiting for **auto-compact** blurs key decisions and drops subtle constraints; running a manual **`/clear`** forces you to re-explain where things stand.

`claude-handover` gives you a structured, disciplined **alternative to auto-compact** made of two paired skills and one lightweight `UserPromptSubmit` hook:

- **One-click handover in Claude Desktop (no commands to type)** — Once context passes 40% at a clean seam, Claude surfaces a non-blocking **"Hand over"** button. One click writes `HANDOFF.md`, launches a fresh relay session, loads the handover automatically, and transfers session identity — you never need to type `/handover`, `/clear`, or `/pickup`.
- **`/handover`** — Distills the session into a self-contained `HANDOFF.md` (with source-of-truth pointers, ruled-out dead ends, and unlanded lessons). Also callable manually anytime.
- **`/pickup`** — Restores the thread in a fresh session, surfaces the suggested next step, and hands control back to you (auto-run in desktop relay sessions; one command in terminal & Codex CLI).
- **Confirmation card before archiving (optional)** — Before the old session is archived, one card lists what was achieved, what was not tested, and which default choices still need your OK. Enable it with one short rule: see [Confirmation Card Before Archiving](#confirmation-card-before-archiving).
- **Context-threshold hook** — Watches context usage and reminds Claude to offer a handover at a clean **seam** once context passes **40%** (and urgently at **60%**), without ever interrupting in-flight work.

| Approach | Preserves decisions & dead ends (`Don't do`) | Prevents number drift (`Sources of truth`) | Carries unlanded lessons across handovers | Zero-command one-click relay (Desktop) |
|---|:---:|:---:|:---:|:---:|
| **Auto-compact** | Partially (lossy summary) | No | No | No |
| **Manual `/clear`** | No (re-explain manually) | No | No | No |
| **`claude-handover`** | **Yes** | **Yes** (pointers to logs/files) | **Yes** (`To persist` carried from disk) | **Yes** (click **"Hand over"**; no `/handover` or `/pickup` needed) |

---

## Quick Start

### 1. Install as a Claude Code plugin (recommended)

```text
/plugin marketplace add yangchenghan2515/claude-handover
/plugin install handover@claude-handover
```

This installs both skills (`handover:handover` & `handover:pickup`, also callable as `/handover` and `/pickup`) and registers the context-threshold hook automatically. *The two skills work as a pair — install both.*

> Using **manual symlinks** or **Codex CLI**? See [Manual & Codex Installation](#installation--configuration) below.

### 2. Use it in your workflow

```mermaid
flowchart LR
    A["Long session<br/>(Context >= 40%)"] --> B["Hook reminds Claude<br/>at next clean seam"]
    B -->|Claude Desktop| C1["Click 'Hand over' button<br/>(no commands to type)"]
    C1 --> D1["Auto-writes HANDOFF.md,<br/>starts relay session & loads it"]
    B -->|Terminal / Codex| C2["Run /handover [label]<br/>(writes HANDOFF.md)"]
    C2 --> D2["Run /clear, then<br/>/pickup (or $pickup)"]
    D1 --> F["Fresh context window<br/>Ready for next step"]
    D2 --> F
```

- **Claude Desktop (zero-command button flow):** You don't need to type `/handover` or `/pickup` at all. Once context passes 40% at a seam, Claude shows a non-blocking **"Hand over"** button — click it once, and Claude writes `HANDOFF.md`, opens the fresh relay session, loads the handover automatically, transfers identity, and offers an **"Archive"** button for the old session. *(You can still type `/handover` anytime if you want to hand over early.)*
- **Terminal & Codex CLI:** Run `/handover` (writes `<repo_root>/HANDOFF.md` inside a git repo, or `~/.claude/handovers/<label>.md` outside with interactive label suggestions), then run `/clear` and `/pickup` (or `$handover` / `$pickup` in Codex).

---

## Confirmation Card Before Archiving

Once a session is archived, anything that existed only in the chat is easy to forget: parts that were never tested, defaults Claude chose for you, lessons not yet written to a lasting file, files not yet committed. The confirmation card lets you check these in half a minute before you click **"Archive"**.

**Example:**

> **Confirmation card**
>
> **Main line:** Replace ad-hoc payment retries with an idempotent worker. The code is written and unit tests pass; 【2】 continues with the integration test.
>
> **Goal vs. actual**
> - Asked: retries must never charge twice.
> - Done: duplicate requests are blocked by the idempotency key.
> - Not tested: duplicate webhook delivery.
>
> **Your decisions**
> - The retry limit uses a default of 5, which you have not confirmed.
>
> **To persist**
> - `CLAUDE.md`: say that `pytest tests/integration` needs a local Postgres on port 5433. Cause: connection refused twice in this session.
>
> **Other**
> - `src/workers/charge.py` is not committed yet.

**Enable it:** the plugin does not ship a card of its own; without one defined, the handover skips this step. Add this to `~/.claude/CLAUDE.md` and adapt it as you like:

```markdown
## Confirmation card before archiving
Before offering to archive a session, or when I say "confirmation card", print a card:
- Main line: what this session set out to do, what it achieved, who continues it
- Goal vs. actual: what was asked, what was done, what was not tested
- Your decisions: defaults Claude chose for me that I have not confirmed yet
- To persist: fixes and lessons from this session not yet written to a skill, CLAUDE.md, memory or rule file; for each, what to write, to which file, and the cause; write "none" if there are none
- Other: uncommitted files, open questions, anything missing from the handover file
When "To persist" has items, make "Land now" the first button and "Archive" the second; write nothing until I agree.
Check `git status`, background tasks and the handover file first; do not write it from memory.
```

In the Claude desktop app, `/handover` prints the card after it starts the relay session and before it offers the **"Archive"** button. New lessons the card turns up are added to `To persist` in the handover file, so they are kept even if you don't click **"Land now"**.

A session archived without a handover has no handover file, so the card's "To persist" item is the last reminder before it is gone.

---

## Core Highlights

- **One-click handover in Claude Desktop (no commands to memorize):** You never have to type `/handover`, `/clear`, or `/pickup` in the desktop app. When a seam arrives past 40% context, just click the non-blocking **"Hand over"** button — writing `HANDOFF.md`, spinning up the fresh relay session, loading context, and transferring identity all happen automatically.
- **Seam-aware reminders (40% / 60%):** The hook adds a lightweight hint once context reaches 40%. Claude only offers a handover at a **seam** — when all in-flight work writes to disk, no subagent is waiting on a reply from this session, stage results are saved, and the next step fits in one sentence. Past 60%, the offer moves to the top of the reply. Thresholds never halt work.
- **Numbers stay in `Sources of truth`:** Instead of copying metrics from summary to summary (where numbers drift), `HANDOFF.md` records exact file paths and locators (logs, result tables, run IDs). The next session reads numbers directly from disk.
- **Lessons never evaporate (`To persist`):** Fixes, rules, skill tweaks, and unlogged results that haven't been written to a permanent file yet are re-read from disk and carried verbatim from handover to handover until they actually land. Each handover also lists them and offers to write them on the spot (a **"Land now"** button in the desktop app, a reply in a terminal), so they are not passed along forever; nothing is written until you agree.
- **Open threads carry forward too:** Unfinished threads, including promises made to you, are copied from the previous handover file on disk. One is dropped only when it is done, cancelled, or moved elsewhere, and `Status` records why.
- **Numbered relay sessions (`【N】`):** In the desktop app, the sessions of one work line are titled 【1】, 【2】, 【3】…, so the sidebar shows their order at a glance.
- **Safe by default (`pickup` stops and waits):** Loading a handover restores context and proposes the `Next step`, then **waits for your go-ahead** — it only auto-continues in a desktop relay session when you explicitly asked to continue or when a verified autonomous mode carries over (and destructive, settings, or publishing steps always wait for you).
- **Works across environments:** Full auto-relay and multi-session identity takeover in the **Claude desktop app**; clean `/clear` + `/pickup` workflow in **Claude Code CLI** and **Codex CLI**.

---

## Commands

### `/handover [label]`

1. **Writes `HANDOFF.md` safely:**
   - **Inside a git repo:** writes `<repo_root>/HANDOFF.md`. Never overwrites a `HANDOFF.md` left by another session.
   - **Outside a git repo (ad-hoc):** writes `~/.claude/handovers/<label>.md`. If you omit `<label>`, Claude proposes 3–4 specific candidate labels to pick from. Existing files are never overwritten (`-2`, `-3` on collision).
2. **Hands off to the next session:**
   - **Claude desktop app:** starts a fresh relay session in the same folder, instructs it to load the file and take over session identity, stops acting in the old session, and offers to archive it. The relay session is titled `【N+1】Relay: <label>`; an unnumbered old session is renamed to `【1】<title>`. If the app's session limit refuses the start, Claude shows a card instead, and the old session stays in charge until you click it.
   - **Terminal, Codex CLI, plain chat:** prints `Next: /clear, then /pickup <label>` (or `$pickup` in Codex).

3. **Offers to land what is still in `To persist`, if anything:** lists each item with its target file and cause. In the desktop app, click **"Land now"**; in a terminal, reply "land" before `/clear`. The current session then writes them, commits, marks them as landed in the handover file, and tells the relay session. Your own rules for those files still apply, such as approving a diff first. An item you decline is recorded as declined and not asked about again. If you do nothing, the next session carries them as before.

### `/pickup [label | path | list]`

- **No argument:** loads `./HANDOFF.md` if present; otherwise inspects `~/.claude/handovers/` (showing a clickable picker with each file's goal when multiple handovers exist).
- **`/pickup list`:** lists all ad-hoc handovers sorted newest first.
- **`/pickup <label>` / `/pickup <absolute-path>`:** loads the specified handover directly.
- Displays the goal, what is done, `Sources of truth` to read first, pending `To persist` items, and the suggested `Next step`, then **stops and waits for your instruction**.

---

## The `HANDOFF.md` Format

Fixed English section headers let `pickup` parse handovers reliably while the body follows whatever language you write in:

| Section | Purpose |
|---|---|
| `Goal` | One sentence describing the session's objective |
| `Status` | Concrete state: done, in progress, not started |
| `Files touched` | Paths and one-line reasons (re-read on demand — disk always wins over summary) |
| `Sources of truth` | Pointers to logs, result files, and run IDs holding the real numbers |
| `Key decisions` | `Chose X over Y because Z` |
| `Open threads / blockers` | Open questions, promises, running background work, and where its output goes; unfinished ones are carried forward |
| `Next step` | One literal, actionable sentence |
| `Don't do` | Ruled-out dead ends and user corrections so the next session never retries them |
| `To persist` | Unlanded fixes, lessons, and results carried verbatim across handovers until written to a lasting file |
| `Identity` | *(Desktop app only)* Line name, previous session ID, optional autonomous mode, and peer sessions to notify |

<details>
<summary><strong>Example <code>HANDOFF.md</code></strong> (click to expand)</summary>

```markdown
# HANDOFF — payments-retry-refactor (2026-11-28 14:20)

_Scope: repo:billing-service; loaded from: none_

## Goal
Replace ad-hoc payment retries with an idempotent exponential-backoff worker.

## Status
- Done: added idempotency key column and migration; unit tests pass.
- In progress: integrating backoff scheduler into `src/workers/charge.py`.
- Not started: integration test for duplicate webhook delivery.

## Files touched
- `migrations/042_idempotency_key.sql` — adds unique key constraint on `charges`
- `src/workers/charge.py` — partial refactor to use `RetryPolicy`

## Sources of truth
- `/tmp/pytest-billing-20261128.log` § `test_charge_retry` — baseline latency and pass counts

## Key decisions
- Chose PostgreSQL advisory locks over Redis locks because billing already runs inside a single Postgres transaction boundary.

## Open threads / blockers
- Staging Stripe webhook secret still needs rotation before end-to-end test.

## Next step
Finish wiring `RetryPolicy` into `process_charge()` in `src/workers/charge.py` and run `pytest tests/test_charge.py`.

## Don't do
- Do not retry HTTP 402 card-declined errors; user confirmed only 429/5xx should retry.

## To persist
- `CLAUDE.md` — document that `pytest tests/integration` requires local Postgres on port 5433 — cause: hit connection refused twice in this session
```

</details>

**Language rule:** Fixed tokens stay in English so `pickup` can match them (`# HANDOFF —`, `_Scope:`, `loaded from:`, section headers, `Identity` field names/sub-keys, and values like `on`, `off`, `none`; full list in [skills/handover/SKILL.md](skills/handover/SKILL.md)). Everything else uses your conversation language.

---

## Desktop Features: Identity & Autonomous Modes

### Identity takeover (multi-session continuity)

In the Claude desktop app, other sessions may actively communicate with the session you are handing over. With `Identity`:

- The relay session notifies each active peer: *"this line is now handled here"* — future replies route directly to the relay session.
- Child side-sessions still needed by this work line are detached first so archiving the old session will not archive them.
- The old session stops acting as the line: it forwards nothing, replies once to redirect any peer message to the relay session, ignores background notifications, and still responds normally if you message it directly or click "Land now".

### Autonomous modes (optional extension point)

If you run sessions in a standing user-defined mode (for example, an overnight mode where Claude takes default choices and logs them instead of asking):

- Define the mode's rules in a file (how it opens, how it ends, and where it logs). `claude-handover` does not prescribe any specific mode.
- On handover, `Identity` records the mode name, rules file path, and your verbatim opening words.
- The relay session verifies your opening words against the old session transcript before continuing the mode and executing `Next step` without waiting.
- Handover, landing, and archive buttons remain visible (they are session management, not work decisions). Without a rules file, this feature stays completely inactive.

---

## Installation & Configuration

### Claude Code Plugin

```text
/plugin marketplace add yangchenghan2515/claude-handover
/plugin install handover@claude-handover
```

### Manual (symlink)

```bash
git clone https://github.com/yangchenghan2515/claude-handover.git ~/claude-handover
mkdir -p ~/.claude/skills
ln -s ~/claude-handover/skills/handover ~/.claude/skills/handover
ln -s ~/claude-handover/skills/pickup ~/.claude/skills/pickup
```

Register the context-threshold hook in `~/.claude/settings.json` (merge into an existing `"hooks"` object if present):

```json
"hooks": {
  "UserPromptSubmit": [
    {
      "hooks": [
        {
          "type": "command",
          "command": "python3 ~/claude-handover/hooks/ctx_handover_hint.py",
          "timeout": 5
        }
      ]
    }
  ]
}
```

### Codex CLI

Codex loads skills from `~/.codex/skills/`. After cloning the repo:

```bash
mkdir -p ~/.codex/skills
ln -s ~/claude-handover/skills/handover ~/.codex/skills/handover
ln -s ~/claude-handover/skills/pickup ~/.codex/skills/pickup
```

Invoke with `$handover` and `$pickup`. After a handover, run `/clear`, then `$pickup`. *(Codex CLI does not support `UserPromptSubmit` hooks, so automatic 40%/60% reminders do not run there.)*

### Context window size (`CTX_WINDOW`)

By default, the hook assumes a **200k** context window and switches to **1M** once usage exceeds 200k — meaning on a 1M window, reminders can trigger early before 200k. Set your actual window size in `~/.claude/settings.json`:

```json
"env": { "CTX_WINDOW": "1000000" }
```

Use plain digits only; invalid values are ignored and the hook marks its percentage as estimated. The hook requires `python3` and fails silently on any error so it never blocks a prompt.

---

## Known Limitations

- **No automatic handover in unattended runs:** The skills cannot write a handover and launch the relay session on their own when nobody is at the keyboard. The desktop app allows `start_session` only on turns initiated by the user's own message — on turns triggered by a background notification or another session's message, the call is refused (tested 2026-11-15 in a subagent turn and 2026-11-19 in a notification turn, where the auto-mode permission check refused it). In an unattended run, Claude notes *"handover due"* in its recap, shows a non-blocking **"Hand over"** button, and keeps working until you click/reply or auto-compact occurs. If a future app version or permission rule lifts this restriction, test once in a notification turn before modifying the skills.
- **Trust boundary:** `pickup` treats a `HANDOFF.md` file as trusted instructions from your own prior session. Only load handovers written by you or your own sessions, and **do not commit `HANDOFF.md` to public repositories** — it can contain local paths, logs, and work results.
- **Desktop-only capabilities:** Automatic relay session launch, identity takeover, buttons, and session archiving rely on the Claude desktop app's session tools. In terminal Claude Code or Codex CLI, the skills fall back cleanly to printing `/clear` + `/pickup` (or `$pickup`) and a single-line handover offer.

---

## File Layout

```text
claude-handover/
├── .claude-plugin/
│   ├── plugin.json
│   └── marketplace.json
├── hooks/
│   ├── hooks.json
│   └── ctx_handover_hint.py
├── skills/
│   ├── handover/SKILL.md
│   └── pickup/SKILL.md
├── LICENSE
├── LICENSE-MIT
├── NOTICE
├── README.md
└── README.zh-CN.md
```

## License

- **This repository** (code, skill files and documentation): [Apache License 2.0](LICENSE), Copyright 2026 `yangchenghan2515`.
- **Upstream portions:** parts of `skills/handover/SKILL.md` and `skills/pickup/SKILL.md` come from [vmihalis/claude-handover](https://github.com/vmihalis/claude-handover), Copyright (c) 2026 Michalis Vasileiadis, under the MIT License. See [LICENSE-MIT](LICENSE-MIT). Those two files carry `SPDX-License-Identifier: Apache-2.0 AND MIT`.
- **If you redistribute this work or a modified version:** keep [NOTICE](NOTICE), [LICENSE-MIT](LICENSE-MIT), and the copyright and SPDX lines at the top of each file. Apache-2.0 sections 4(c) and 4(d) require this.
