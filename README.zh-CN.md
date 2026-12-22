# claude-handover

[English](README.md) | **简体中文**

[![Claude Code Plugin](https://img.shields.io/badge/Claude_Code-Plugin-6f42c1)](https://github.com/yangchenghan2515/claude-handover)
[![Codex CLI](https://img.shields.io/badge/Codex_CLI-Compatible-0969da)](#codex-cli)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

> **面向 Claude Code 与 Codex CLI 的一键无损会话交接与上下文续接方案。**  
> 在上下文变重、自动压缩（auto-compact）导致失忆之前，把正在进行的长会话完整接力到一个干净的新会话——不丢目标、不丢决策理由、不踩排过的坑，也不丢实验数据和待落盘经验。**在 Claude 桌面版中，甚至不需要手动输入 `/handover` 或 `/pickup`，点一下按钮即可完成整套交接。** 归档旧会话之前，还可以先出一张 [**确认卡**](#归档前确认卡)，看清哪些没做完、哪些要你拍板。

---

## 为什么需要 `claude-handover`？

长会话越跑越长时，上下文窗口被历史记录填满、模型逐渐变钝：等触发 **自动压缩（auto-compact）**，关键决策和细节容易被压丢；直接手动 **`/clear`**，又得从头翻记录、重新解释背景。

`claude-handover` 提供了一套结构化、可复现的 **替代自动压缩的会话交接工作流**，由两个配套 skill 和一个轻量级 `UserPromptSubmit` hook 组成：

- **桌面端一键交接（无需敲命令）** — 在 **Claude 桌面版** 中，上下文到 40% 后的合适接缝会自动出现不挡工作的 **「交接」按钮**。你不用记也不用手动输入 `/handover`、`/clear` 或 `/pickup`，点一下按钮就会自动写完 `HANDOFF.md`、开启全新接力会话、载入上下文并完成身份交接。
- **`/handover`** — 把当前会话整理为自包含的 `HANDOFF.md`（含事实源指针、已排除死路与待落盘经验），也可随时手动触发。
- **`/pickup`** — 在干净的新会话里载入交接文件，展示目标、进展和建议的下一步，然后把控制权交还给你（桌面版接力会话自动完成载入，终端与 Codex CLI 下仅需一条命令）。
- **归档前确认卡（可选）** — 归档旧会话之前，先用一张卡列出做成了什么、哪些没测到、哪些默认选择还等你确认。加一段规则即可启用，见 [归档前确认卡](#归档前确认卡)。
- **上下文阈值 hook** — 实时监测上下文占用，在达到 **40%**（以及 **60%**）后的合适**接缝**提醒 Claude 提议交接，且从不打断正在进行的工作。

| 方式 | 保留决策理由与死路（`Don't do`） | 防止数据/指标漂移（`Sources of truth`） | 跨多轮交接保留未落盘经验 | 桌面端一键交接（免输命令） |
|---|:---:|:---:|:---:|:---:|
| **自动压缩（auto-compact）** | 部分保留（有损摘要） | 否 | 否 | 否 |
| **手动 `/clear`** | 否（需人工重述） | 否 | 否 | 否 |
| **`claude-handover`** | **是** | **是**（指向磁盘日志与结果文件） | **是**（`To persist` 从磁盘原样续传） | **是**（点一下「交接」按钮即可，免输 `/handover` 与 `/pickup`） |

---

## 快速开始

### 1. 作为 Claude Code 插件安装（推荐）

```text
/plugin marketplace add yangchenghan2515/claude-handover
/plugin install handover@claude-handover
```

插件会自动装好两个 skill（列表中显示为 `handover:handover` 与 `handover:pickup`，短命令 `/handover`、`/pickup` 同样可用）并注册上下文提醒 hook。*两个 skill 配套使用，需要一起安装。*

> 需要**手动软链安装**或用于 **Codex CLI**？见下方 [完整安装与配置](#安装与配置)。

### 2. 日常使用流程

```mermaid
flowchart LR
    A["长会话进行中<br/>(上下文 >= 40%)"] --> B["Hook 在下一个接缝<br/>提醒提议交接"]
    B -->|Claude 桌面版| C1["点击「交接」按钮<br/>(无需手动输入命令)"]
    C1 --> D1["自动写 HANDOFF.md、<br/>开新接力会话并自动载入"]
    B -->|终端 / Codex CLI| C2["运行 /handover [标签]<br/>(写出 HANDOFF.md)"]
    C2 --> D2["执行 /clear 后<br/>运行 /pickup (或 $pickup)"]
    D1 --> F["干净的新上下文窗口<br/>无损接着推进"]
    D2 --> F
```

- **Claude 桌面版（零命令，一键点击交接）**：完全不需要手动输入 `/handover` 或 `/pickup`。当上下文超过 40% 来到合适接缝时，界面会自动给出一个不挡工作的 **「交接」按钮**——点一下即可自动完成写交接、拉起新会话、载入上下文与接管身份，旧会话也会给出「归档」按钮方便收尾。（如果你想提前交接，仍可随时手动输入 `/handover`。）
- **终端与 Codex CLI**：运行 `/handover`（仓库内写 `<仓库根>/HANDOFF.md`，仓库外写 `~/.claude/handovers/<标签>.md` 且支持候选标签点选），再运行 `/clear` 与 `/pickup`（Codex 中为 `$handover` 与 `$pickup`）。

---

## 归档前确认卡

会话一归档，只在对话里出现过的事就很容易被忘掉：没测到的部分、Claude 替你取的默认值、还没写进长期文件的经验、还没提交的文件。确认卡让你在点「归档」之前，用半分钟把这些过一遍。

**效果示例：**

> **归档前确认卡**
>
> **主线**：把临时的支付重试改成支持幂等键的 Worker。代码已写完，单元测试通过；集成测试交给【2】继续。
>
> **目标对照**
> - 要求：重试不能造成重复扣款。
> - 实际：重复请求已被幂等键拦下。
> - 没测到：重复 Webhook 投递。
>
> **要你决定**
> - 重试上限取了默认值 5 次，你还没确认。
>
> **待沉淀**
> - `CLAUDE.md`：写明 `pytest tests/integration` 需要本地 5433 端口的 Postgres。起因：本会话两次连接被拒。
>
> **其他**
> - `src/workers/charge.py` 还没提交。

**启用方法**：插件本身不内置确认卡，没有定义时交接会跳过这一步。把下面这段加进 `~/.claude/CLAUDE.md` 即可，内容可以按自己的习惯改：

```markdown
## 归档前确认卡
提议归档会话之前，或者我说「确认卡」时，先输出一张确认卡：
- 主线：这个会话要解决什么、做成了什么、由谁接着做
- 目标对照：要求了什么、实际做了什么、哪些没有测到
- 要你决定：Claude 替我取了默认值、但我还没确认的选择
- 待沉淀：这个会话里得到、但还没写进 skill、CLAUDE.md、记忆或规则文件的修补和经验，逐条写明写什么、写到哪个文件、起因；没有就写「无」
- 其他：未提交的文件、未决问题、交接文件里没写到的事
「待沉淀」有内容时，第一个按钮给「落地建议」，第二个才是「归档」；我同意之前不要写入。
写之前先查 `git status`、后台任务和交接文件，不要只凭记忆写。
```

在 Claude 桌面版中，`/handover` 开好接力会话后，会先输出确认卡，再给出「归档」按钮。确认卡查出的新经验会补进交接文件的 `To persist`，你不点「落地建议」也不会丢。

不交接、直接归档的会话没有交接文件，「待沉淀」这一项就是归档前最后一次提醒。

---

## 核心亮点

- **桌面端一键交接，零命令负担**：在 Claude 桌面版中，你不需要记也不需要手敲 `/handover`、`/clear` 或 `/pickup`——看到接缝处弹出的不阻塞「交接」按钮点一下，写 `HANDOFF.md`、开新接力会话、自动载入上下文和身份交接一条龙自动完成。
- **40% / 60% 接缝式提醒，绝不乱打断**：上下文到 40% 后，hook 在每个回合给 Claude 加一行轻提示；Claude 只在下一个**接缝（seam）**提议交接——即在飞工作都把输出写进文件、没有子代理在等本会话消息、当前阶段结果已落盘、且下一步能写成一句话。超过 60% 时，提议移至回复最开头。阈值不会暂停任何任务。
- **数字只信源头（`Sources of truth`）**：为了避免指标和实验数字在多次交接摘要里越抄越歪，`HANDOFF.md` 只记录日志、结果文件和 run ID 的精确路径与定位符，下一个会话直接回源文件核数。
- **经验跨会话不丢失（`To persist`）**：还没来得及写入 skill、`CLAUDE.md`、规则文件或实验日志的修补与教训，每次交接都会从磁盘重读并原样带到下一份交接中，直到真正落地。每次交接还会当场逐条列出，问你要不要马上写进去（桌面版是「落地建议」按钮，终端里直接回复），避免一直往后传却没人写；你同意之前不会写入任何文件。
- **未完事项同样续传**：没做完的事（包括答应过你的）会从磁盘上的上一份交接文件逐条带过来；只有做完、取消或转给别处才会去掉，并在 `Status` 里写明原因。
- **接力会话自动编号（`【N】`）**：在桌面版中，同一条工作线的会话标题依次为【1】、【2】、【3】……，在侧边栏一眼就能看出先后。
- **默认安全可控（载入即停）**：`/pickup` 载入后会清晰呈现目标、进度和建议的下一步，然后**停下等你指示**；仅在桌面版由旧会话拉起的接力会话里，且你在旧会话明确要求继续、或自主模式核实转入时才自动执行（涉及删除数据、修改设置、对外发布等动作一律等你确认）。
- **跨工具兼容**：在 **Claude 桌面版** 支持自动起新会话与多会话身份继承；在 **Claude Code 终端** 与 **Codex CLI** 中平滑退回 `/clear` + `/pickup` 工作流。

---

## 命令说明

### `/handover [标签]`

1. **安全写出交接文件**：
   - **在 git 仓库里**：写到 `<仓库根>/HANDOFF.md`。别的会话留下的 `HANDOFF.md` 不会被覆盖。
   - **不在仓库里（临时/跨仓库会话）**：写到 `~/.claude/handovers/<标签>.md`。没给标签时，Claude 先给出 3–4 个具体候选标签让你选；同名文件不覆盖，自动追加 `-2`、`-3`。
2. **开启下一个会话**：
   - **Claude 桌面版**：在同一文件夹自动开启接力会话，指示其载入交接文件并接手身份；旧会话停止作为工作线行动，并提议归档自己。接力会话的标题为 `【N+1】接力：<标签>`；旧会话没有编号时会改名为 `【1】<原标题>`。如果应用的会话数量限制拒绝了启动，Claude 会改为给出一张卡片，在你点击之前仍由旧会话负责这条线。
   - **终端、Codex CLI、普通对话**：打印 `Next: /clear, then /pickup <标签>`（Codex 为 `$pickup`）。

3. **`To persist` 有内容时，询问是否落实**：逐条列出写什么、写到哪个文件、起因。桌面版点「落地建议」，终端里在 `/clear` 之前回复「落地」，当前会话就会写入并提交，在交接文件里记为已落地，再通知接力会话。你对这类文件自己的规矩照旧，例如先看改动再批准。你拒绝的条目会记为已拒绝，不再反复问。不理会则照旧由下一个会话带着。

### `/pickup [标签 | 路径 | list]`

- **不带参数**：优先使用当前目录的 `./HANDOFF.md`；否则从 `~/.claude/handovers/` 查找（有多份时弹出附带每份目标说明的点选列表）。
- **`/pickup list`**：按修改时间倒序列出 `~/.claude/handovers/` 中的全部交接文件。
- **`/pickup <标签>` / `/pickup <绝对路径>`**：直接载入指定交接文件。
- 载入后简要展示目标、已完成事项、需先核对的 `Sources of truth`、待落盘的 `To persist` 与建议的 `Next step`，随后**停下等你指示**。

---

## `HANDOFF.md` 格式规范

小节标题保持固定英文，方便 `pickup` 稳定解析；正文跟随你使用的语言：

| 小节 | 内容 |
|---|---|
| `Goal` | 一句话目标 |
| `Status` | 已完成、进行中、未开始的具体状态 |
| `Files touched` | 改过的文件路径与一句理由（后续按需重读，始终以磁盘为准） |
| `Sources of truth` | 数字所在的日志、结果文件与 run ID 指针；下一会话从源文件读数，不从 `Status` 抄 |
| `Key decisions` | 选了 X 没选 Y，因为 Z |
| `Open threads / blockers` | 未决问题、答应过的事、还在跑的后台工作及其输出文件位置；没做完的会续传 |
| `Next step` | 一句可直接执行的下一步动作 |
| `Don't do` | 已经排除的死路和用户纠偏，防止下一会话重复踩坑 |
| `To persist` | 还没写进长期文件的修补、经验和结果；每次交接原样续传，直到落地 |
| `Identity` | *（仅桌面版）* 这条工作线的名称、上一个会话、开启中的自主模式、要通知的对端会话 |

<details>
<summary><strong>查看一份精简的 <code>HANDOFF.md</code> 示例</strong>（点击展开）</summary>

```markdown
# HANDOFF — payments-retry-refactor (2026-11-28 14:20)

_Scope: repo:billing-service; loaded from: none_

## Goal
将临时的支付重试逻辑重构为支持幂等键的指数退避 Worker。

## Status
- 已完成：新增幂等键字段与数据库迁移脚本，单元测试通过。
- 进行中：正在将退避调度器接入 `src/workers/charge.py`。
- 未开始：补齐重复 Webhook 投递的集成测试。

## Files touched
- `migrations/042_idempotency_key.sql` — 为 `charges` 表增加唯一幂等键约束
- `src/workers/charge.py` — 接入 `RetryPolicy`（进行中）

## Sources of truth
- `/tmp/pytest-billing-20261128.log` § `test_charge_retry` — 基线延迟与通过数

## Key decisions
- 选用 PostgreSQL advisory lock 而非 Redis 锁，因为计费流程本身就在同一个 Postgres 事务边界内。

## Open threads / blockers
- 端到端测试前还需要轮换 staging 环境的 Stripe webhook secret。

## Next step
完成 `src/workers/charge.py` 中 `process_charge()` 对 `RetryPolicy` 的接入，并运行 `pytest tests/test_charge.py`。

## Don't do
- 不要对 HTTP 402（银行卡被拒）进行重试；用户已确认仅重试 429 与 5xx。

## To persist
- `CLAUDE.md` — 补充说明 `pytest tests/integration` 需要本地 5433 端口的 Postgres — cause: 本会话踩了两次连接被拒
```

</details>

**语言规则**：固定记号保持英文以便 `pickup` 匹配，包括标题行的 `# HANDOFF —`、`_Scope:` 与 `loaded from:`、小节标题、`Identity` 字段名与子键，以及 `on`、`off`、`none` 等取值（完整清单见 [skills/handover/SKILL.md](skills/handover/SKILL.md) 的 Language 一节）。其余正文全部跟随你的对话语言。

---

## 桌面版进阶能力：身份继承与自主模式

### 身份继承：让新会话无缝接手这条线

在 Claude 桌面版中，其他会话可能正在与当前会话协作通信。借助 `Identity`：

- 接力会话会主动通知每个活跃对端：「这条线现在由本会话负责」，后续回复自动发往接力会话。
- 这条线仍需保留的子会话会先被 detach，避免归档旧会话时被连带归档。
- 旧会话不再代劳或转发：收到其他会话消息时只回复一次指向接力会话；后台通知不回复；但如果你本人在旧会话里发话，或点了「落地建议」，它仍会照常帮你处理。

### 自主模式（可选扩展点）

如果你在某个自定义的常驻规则模式下工作（例如夜间值守模式：遇到选择取默认值并记录日志而不打断提问）：

- 将该模式的规则写入单独文件（写明如何开启、如何结束、日志路径）。`claude-handover` 本身不内置或写死任何具体模式。
- 交接时，`Identity` 记录模式名、规则文件路径以及你开启模式时的原话。
- 接力会话会在旧会话记录中核实你的原话，核验通过后才续上该模式并直接执行下一步。
- 交接、落地和归档按钮在模式中照常显示（它们属于会话管理，不属于工作抉择）。没有规则文件时，此机制不会生效。

---

## 安装与配置

### 作为 Claude Code 插件

```text
/plugin marketplace add yangchenghan2515/claude-handover
/plugin install handover@claude-handover
```

### 手动安装（软链）

```bash
git clone https://github.com/yangchenghan2515/claude-handover.git ~/claude-handover
mkdir -p ~/.claude/skills
ln -s ~/claude-handover/skills/handover ~/.claude/skills/handover
ln -s ~/claude-handover/skills/pickup ~/.claude/skills/pickup
```

再将上下文提醒 hook 合并进 `~/.claude/settings.json`（如已有 `"hooks"` 字段请合并进去）：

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

Codex 从 `~/.codex/skills/` 加载 skill。先按上方「手动安装」克隆仓库，再执行：

```bash
mkdir -p ~/.codex/skills
ln -s ~/claude-handover/skills/handover ~/.codex/skills/handover
ln -s ~/claude-handover/skills/pickup ~/.codex/skills/pickup
```

之后使用 `$handover` 与 `$pickup` 调用（Codex 用 `$` 触发 skill）。交接后先运行 `/clear`，再运行 `$pickup`。*（Codex CLI 暂无 `UserPromptSubmit` hook，因此不提供自动上下文提醒。）*

### 上下文窗口配置（`CTX_WINDOW`）

hook 默认按 **200k** 窗口计算，上下文超过 200k 后自动改按 **1M** 计算；因此在 1M 窗口下，200k 之前的提醒会偏早。可在 `~/.claude/settings.json` 中显式设置实际窗口大小：

```json
"env": { "CTX_WINDOW": "1000000" }
```

只填纯数字；非纯数字会被忽略，hook 会在提醒中标注百分比为估算值。hook 依赖 `python3`，发生任何异常时静默退出，绝不阻塞你的输入。

---

## 已知局限

- **无人在场时不能自动交接**：没有人在键盘前时，skill 无法自行写交接并拉起接力会话。Claude 桌面版只在用户本人发话触发的回合允许调用 `start_session`；后台通知或其他会话消息触发的回合会被拒绝（2026-11-15 于子代理回合实测，2026-11-19 于通知回合实测被 auto mode 权限检查拒绝）。因此无人值守时，Claude 会在 recap 中写「该交接了」、展示不阻塞工作的「交接」按钮并继续工作，直到你点击或发话（否则运行至自动压缩）。如后续版本或权限规则放开此限制，请先在通知回合实测后再修改 skill。
- **信任边界**：`pickup` 会将 `HANDOFF.md` 视为你自己上一个会话留下的指令。请只载入你本人或你自己的会话生成的文件，且**不要将 `HANDOFF.md` 提交到公开仓库**（其中可能包含本地路径与工作结果）。
- **桌面版专属能力**：身份继承、自动开启接力会话、交接/归档按钮依赖 Claude 桌面版的会话工具；在终端或 Codex CLI 中，skill 会自动退回打印 `/clear` + `/pickup`（或 `$pickup`），并将交接提议改为回复中的一行文字。

---

## 文件结构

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

## 许可

- **本仓库**（代码、skill 文件和文档）：[Apache License 2.0](LICENSE)，Copyright 2026 `yangchenghan2515`。
- **上游部分**：`skills/handover/SKILL.md` 和 `skills/pickup/SKILL.md` 有部分内容来自 [vmihalis/claude-handover](https://github.com/vmihalis/claude-handover)，Copyright (c) 2026 Michalis Vasileiadis，按 MIT 许可，见 [LICENSE-MIT](LICENSE-MIT)。这两个文件标 `SPDX-License-Identifier: Apache-2.0 AND MIT`。
- **再分发本作品或修改版时**：保留 [NOTICE](NOTICE)、[LICENSE-MIT](LICENSE-MIT)，以及每个文件开头的版权行和 SPDX 行。这是 Apache-2.0 第 4(c)、4(d) 条的要求。
