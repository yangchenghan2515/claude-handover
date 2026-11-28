# claude-handover

**English** | [简体中文](README.zh-CN.md)

Two Claude Code skills and one hook that move a long session to a fresh one without losing the thread.

- **`handover`** writes a structured `HANDOFF.md`. In the Claude desktop app it then starts the relay session itself.
- **`pickup`** loads a `HANDOFF.md` in the new session and shows the suggested next step.
- **The hook** reminds Claude to offer a handover when the context passes 40 % and 60 %.

The two skills work as a pair: install both.

---

## What it does

### `/handover [label]`

1. Writes the handover file.
   - Inside a git repo: `<repo_root>/HANDOFF.md`. It never overwrites a `HANDOFF.md` that another session left.
   - Outside a repo: `~/.claude/handovers/<label>.md`. Without a label, Claude suggests 3–4 labels to pick from. Files are never overwritten (`-2`, `-3` on collision).
2. Starts the next session.
   - **Claude desktop app:** starts a relay session in the same folder and tells it to load the file. The relay session takes over this session's identity (see below). The old session stops acting and offers to archive itself.
   - **Terminal, Codex CLI, plain chat:** prints `Next: /clear, then /pickup <label>`.

### `/pickup [label | path | list]`

- No argument: uses `./HANDOFF.md`, or picks from `~/.claude/handovers/` (a click-to-pick list when there are several).
- Loads the file, shows the goal, what is done and the suggested next step, then **stops and waits for you**. It runs the next step on its own only in a relay session that the old session started (desktop app), and only when you asked the old session to continue, or when an autonomous mode was carried over and verified. Steps that delete data, change settings or publish something still wait for you.

### When Claude offers a handover

The hook adds one line for Claude on every turn once the context is at 40 % or more. Claude then offers a handover at the next **seam**: every piece of work still in flight writes to a file, no subagent waits for a message from this session, the stage's results are on disk, and the next step fits in one sentence. Past 60 % the offer comes first in the reply. In the desktop app the offer is a non-blocking "Hand over" button. The thresholds never stop work.

---

## The HANDOFF.md format

Fixed section headers, so `pickup` can parse them:

| Section | Holds |
|---|---|
| `Goal` | One sentence |
| `Status` | Done, in progress, not started |
| `Files touched` | Paths and one-line reasons |
| `Sources of truth` | Pointers to the logs and result files that hold the numbers. The next session reads numbers there, not from `Status` |
| `Key decisions` | Chose X over Y because Z |
| `Open threads / blockers` | Open questions, running work and where its output goes |
| `Next step` | One actionable sentence |
| `Don't do` | Dead ends already ruled out |
| `To persist` | Fixes, lessons and results not yet written to a lasting file. Carried forward from handover to handover until they land |
| `Identity` | Desktop app only: the line's name, the previous session, an open autonomous mode, and the peer sessions to notify |

**Language.** Fixed tokens stay in English so `pickup` can match them: the title line `# HANDOFF —`, `_Scope:` and `loaded from:`, the section headers, the `Identity` field names and sub-keys, and values such as `on`, `off` and `none` (the full list is in the skill's Language section). Everything else follows the language you write in.

---

## Identity: the new session becomes the line

In the desktop app, other sessions may be talking to the session you hand over. With `Identity`:

- The relay session messages each peer: "this line is now handled here". Replies then go to the relay session.
- Side sessions that the line still needs are detached first, so archiving the old session does not archive them.
- The old session forwards nothing. A message from another session gets one reply that points to the relay session; notifications get no reply. If you write to the old session yourself, it still does what you ask.

## Autonomous modes (optional)

Some users run a session in a standing mode with their own rules, for example an overnight mode where Claude takes default choices and logs them instead of asking. The skills do not define such a mode. If you have one:

- Write its rules in a file. The file should say how you open the mode, how it ends, and where it logs.
- When a session in that mode hands over, `Identity` records the mode, the rules file, and your opening words. The relay session finds your words in the old transcript, then continues the mode and its next step without waiting.
- The handover and archive buttons still show in the mode: they are session management, not choices about the work.

Without a rules file, this does nothing.

---

## Install

### As a Claude Code plugin

```
/plugin marketplace add yangchenghan2515/claude-handover
/plugin install handover@claude-handover
```

The plugin installs both skills and registers the hook. The skills are listed as `handover:handover` and `handover:pickup`; the short commands `/handover` and `/pickup` work too.

### Manual (symlink)

```bash
git clone https://github.com/yangchenghan2515/claude-handover.git ~/claude-handover
mkdir -p ~/.claude/skills
ln -s ~/claude-handover/skills/handover ~/.claude/skills/handover
ln -s ~/claude-handover/skills/pickup ~/.claude/skills/pickup
```

Then add the hook to `~/.claude/settings.json` (merge it into an existing `"hooks"` object if you have one):

```json
"hooks": {
  "UserPromptSubmit": [
    { "hooks": [ { "type": "command", "command": "python3 ~/claude-handover/hooks/ctx_handover_hint.py", "timeout": 5 } ] }
  ]
}
```

### Codex CLI

Codex loads skills from `~/.codex/skills/`. Clone the repo first (see Manual above), then:

```bash
mkdir -p ~/.codex/skills
ln -s ~/claude-handover/skills/handover ~/.codex/skills/handover
ln -s ~/claude-handover/skills/pickup ~/.codex/skills/pickup
```

Then call them with `$handover` and `$pickup` (Codex invokes skills with `$`). After a handover, run `/clear`, then `$pickup`. Codex has no hook, so there are no context reminders there.

### Context window

The hook assumes a 200k window and switches to 1M once the context is past 200k. On a 1M window it therefore reminds you too early until then. Set the real size in `~/.claude/settings.json`:

```json
"env": { "CTX_WINDOW": "1000000" }
```

Use plain digits. Any other value is ignored, and the hook marks its percent as guessed.

The hook needs `python3`. It never blocks a prompt: on any error it prints nothing.

---

## Known limitations

**No automatic handover in unattended runs.** The skills cannot write a handover and start the relay session on their own while nobody is at the keyboard.

- The desktop app starts a session (`start_session`) only on a turn that your own message started. On a turn that a background notification or another session's message started, the call is refused (tested 2026-11-15 in a subagent turn and 2026-11-19 in a notification turn, where the auto-mode permission check refused it).
- Effect: in an unattended run, Claude writes "handover due" in its recap, shows a non-blocking "Hand over" button, and keeps working. The handover happens when you click the button or write. If nobody does, the session runs on until auto-compact.
- If a later app version or a permission rule lets the call through on such turns, test it once in a notification turn before you change the skills.

**Trust.** `pickup` treats a HANDOFF file as instructions from your own earlier session. Load only files that you or your own sessions wrote, and do not commit `HANDOFF.md` to a public repository: it can hold paths and results from your work.

**Desktop-only parts.** Identity takeover, starting the relay session, the buttons and archiving use the desktop app's session tools. In a terminal or Codex the skills fall back to printing `/clear` and `/pickup`, and offer a handover as one line instead of a button.

---

## File layout

```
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
├── LICENSE-docs
├── README.md
└── README.zh-CN.md
```

## License

- Code and skill files (`skills/`, `hooks/`, `.claude-plugin/`): MIT. See [LICENSE](LICENSE). Based on [vmihalis/claude-handover](https://github.com/vmihalis/claude-handover).
- Documentation (the two README files): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [LICENSE-docs](LICENSE-docs). If you reuse or adapt it, credit yangchenghan2515, link to this repository, and say what you changed.
