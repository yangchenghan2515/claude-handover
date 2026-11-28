# claude-handover

[English](README.md) | **简体中文**

两个 Claude Code skill 加一个 hook，把一个越来越长的会话交给新会话接着做，不丢线索。

- **`handover`**：写一份结构化的 `HANDOFF.md`。在 Claude 桌面版里，它接着自己开接力会话。
- **`pickup`**：在新会话里载入 `HANDOFF.md`，给出建议的下一步。
- **hook**：上下文过 40% 和 60% 时，提醒 Claude 提议交接。

两个 skill 配套使用，要一起装。

---

## 功能

### `/handover [标签]`

1. 写交接文件。
   - 在 git 仓库里：写到 `<仓库根>/HANDOFF.md`。别的会话留下的 `HANDOFF.md` 不会被覆盖。
   - 不在仓库里：写到 `~/.claude/handovers/<标签>.md`。没给标签时，Claude 先给 3–4 个候选标签让你选。同名文件不覆盖，自动加 `-2`、`-3`。
2. 开下一个会话。
   - **Claude 桌面版**：在同一个文件夹里开接力会话，让它载入交接文件。接力会话接手旧会话的身份（见下文）。旧会话不再做事，并提议归档自己。
   - **终端、Codex CLI、普通对话**：打印 `Next: /clear, then /pickup <标签>`。

### `/pickup [标签 | 路径 | list]`

- 不带参数：用 `./HANDOFF.md`；没有就从 `~/.claude/handovers/` 里选（有多份时弹出点选列表）。
- 载入文件，显示目标、已完成的事和建议的下一步，然后**停下等你指示**。只有在旧会话开出的接力会话里（桌面版），并且你在旧会话里要求过接着做、或者自主模式已经核实并转过来时，才直接执行下一步。删除数据、改设置、对外发布这类步骤仍然等你。

### Claude 什么时候提议交接

上下文到 40% 以后，hook 每个回合给 Claude 加一行提醒。Claude 在下一个**接缝**提议交接。接缝要同时满足：在飞的工作都把输出写进文件；没有子代理在等本会话的消息；本阶段的结果已经落盘；下一步能写成一句话。过 60% 时，提议放在回复的最开头。在桌面版里，提议是一个不挡工作的「交接」按钮。阈值不会停下任何工作。

---

## HANDOFF.md 格式

小节标题固定，`pickup` 按标题解析：

| 小节 | 内容 |
|---|---|
| `Goal` | 一句话目标 |
| `Status` | 已完成、进行中、没开始 |
| `Files touched` | 改过的文件和一句理由 |
| `Sources of truth` | 数字所在的日志和结果文件的指针。下一个会话从这里读数字，不从 `Status` 抄 |
| `Key decisions` | 选了 X 没选 Y，因为 Z |
| `Open threads / blockers` | 未决问题、还在跑的工作和它的输出位置 |
| `Next step` | 一句能直接执行的话 |
| `Don't do` | 已经排除的死路 |
| `To persist` | 还没写进长期文件的修补、经验和结果。每次交接都原样带过去，直到落地 |
| `Identity` | 只在桌面版：这条线的名字、上一个会话、开着的自主模式、要通知的对端会话 |

**语言**：固定记号保持英文，方便 `pickup` 匹配：标题行的 `# HANDOFF —`、`_Scope:` 和 `loaded from:`、小节标题、`Identity` 的字段名和子键，以及 `on`、`off`、`none` 这类取值（完整清单见 skill 的 Language 一节）。其余内容跟随你使用的语言。

---

## 身份继承：新会话接手这条线

在桌面版里，别的会话可能正在和要交接的会话通信。有了 `Identity`：

- 接力会话给每个对端发一条消息：「这条线现在由本会话负责」。之后对端的回复就发到接力会话。
- 这条线还要用的子会话，交接时先 detach，归档旧会话时不会被连带归档。
- 旧会话不转发。别的会话发来消息，它回一句，指向接力会话；通知不回。你本人在旧会话里发话，它照常帮你做。

## 自主模式（可选）

有的用户让会话在一个常驻模式里跑，规则由自己定。例如夜间模式：Claude 遇到选择取默认值并记录，不提问。这两个 skill 不定义这种模式。如果你有：

- 把规则写进一个文件。文件里写明怎么开启、怎么结束、日志记在哪里。
- 这种模式下的会话交接时，`Identity` 记下模式、规则文件和你开启时的原话。接力会话在旧会话记录里核到原话，续上模式，并直接执行下一步，不等你。
- 模式里照常显示交接和归档按钮：它们是会话管理，不是工作上的抉择。

没有规则文件时，这部分不起作用。

---

## 安装

### 作为 Claude Code 插件

```
/plugin marketplace add yangchenghan2515/claude-handover
/plugin install handover@claude-handover
```

插件会装好两个 skill，并注册 hook。skill 列表里显示为 `handover:handover` 和 `handover:pickup`，短命令 `/handover`、`/pickup` 也能用。

### 手动安装（软链）

```bash
git clone https://github.com/yangchenghan2515/claude-handover.git ~/claude-handover
mkdir -p ~/.claude/skills
ln -s ~/claude-handover/skills/handover ~/.claude/skills/handover
ln -s ~/claude-handover/skills/pickup ~/.claude/skills/pickup
```

再在 `~/.claude/settings.json` 里加上 hook（已有 `"hooks"` 时并进去）：

```json
"hooks": {
  "UserPromptSubmit": [
    { "hooks": [ { "type": "command", "command": "python3 ~/claude-handover/hooks/ctx_handover_hint.py", "timeout": 5 } ] }
  ]
}
```

### Codex CLI

Codex 从 `~/.codex/skills/` 加载 skill。先按上面「手动安装」克隆仓库，再运行：

```bash
mkdir -p ~/.codex/skills
ln -s ~/claude-handover/skills/handover ~/.codex/skills/handover
ln -s ~/claude-handover/skills/pickup ~/.codex/skills/pickup
```

之后用 `$handover`、`$pickup` 调用（Codex 用 `$` 调 skill）。交接后先运行 `/clear`，再运行 `$pickup`。Codex 没有 hook，所以没有上下文提醒。

### 上下文窗口

hook 默认按 200k 窗口算，上下文超过 200k 后改按 1M 算。所以在 1M 窗口下，200k 之前的提醒会偏早。在 `~/.claude/settings.json` 里写上实际窗口：

```json
"env": { "CTX_WINDOW": "1000000" }
```

只写数字。写成别的值会被忽略，hook 会在提醒里标明百分比是估的。

hook 需要 `python3`。它不会挡住你的输入：出任何错都不输出。

---

## 已知局限

**无人在场时不能自动交接。** 没有人在键盘前时，skill 不能自己写交接、开接力会话。

- 桌面版只在你本人发话的回合里允许开会话（`start_session`）。后台通知或别的会话消息触发的回合里，调用会被拒绝（2026-11-15 在子代理回合实测；2026-11-19 在通知回合实测，被 auto mode 的权限检查拒绝）。
- 结果：无人值守时，Claude 在 recap 里写「该交接了」，显示一个不挡工作的「交接」按钮，工作照常进行。你点按钮或发话时才交接。没人理会时，会话一直跑到自动压缩。
- 以后应用版本或权限规则放开了这种回合，先在通知回合里实测一次，再改 skill。

**信任边界。** `pickup` 把交接文件当作你自己上一个会话留下的指令。只载入你或你自己的会话写的文件；不要把 `HANDOFF.md` 提交到公开仓库，它可能含有你工作中的路径和结果。

**只在桌面版有的部分。** 身份继承、自动开接力会话、按钮和归档，都用桌面版的会话工具。在终端或 Codex 里，skill 退回到打印 `/clear` 和 `/pickup`，提议交接也改成回复里的一行字，没有按钮。

---

## 文件结构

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

## 许可

- 代码和 skill 文件（`skills/`、`hooks/`、`.claude-plugin/`）：MIT，见 [LICENSE](LICENSE)。基于 [vmihalis/claude-handover](https://github.com/vmihalis/claude-handover)。
- 文档（两份 README）：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，见 [LICENSE-docs](LICENSE-docs)。转载或改写时，请署名 yangchenghan2515、附上本仓库链接，并注明改了哪些地方。
