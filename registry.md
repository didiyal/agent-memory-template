# registry — 域与项目区注册表（派生缓存，可重建）

> 与目录树不一致时以目录树为准并重建本表。新建域/项目区/接入点后必须登记。
> **改表两处纪律**：①bump 下方快照日期 ②在 §四 变更日志追加一条——只做其一会形成漂移。

> 快照：____-__-__

## 一、记忆域

| 域 | 权威路径 | owner | access | 内容 |
|---|---|---|---|---|
| people\<人> | {{ROOT}}\people\<人>\ | <人名> | private | portrait / profile / experiences / style / preferences |
| machine\<机器> | {{ROOT}}\machine\<机器>\ | machine | shared | system / agent-stack / known-pitfalls / automation-inventory（verified_at 强制） |
| shared | {{ROOT}}\shared\ | — | shared | methodology + research\ 调研 |

> 裁定：`log.md` 与 `lint\` 属总库基础设施，不入 §一/§二/§三 登记范围（`_archive\` 同理——归档件不登记）。
> 外部人域（本体留在其自己工作区）只登记指针行，并显式标注「本库无实体目录」。

## 二、项目区

| # | 项目区 | 路径 | 关联人 | 领域一句话 | 项目记忆形态（轻量契约/wiki/无） |
|---|---|---|---|---|---|
| 1 | | | | | |

> ⚠️ **易移动的产出物（交接包/导出目录/临时工作区）引用时写「见本表 §二 行N」而非硬编码绝对路径**——归档移动会让指针失效。

## 三、Agent 接入点

| 工具 | 自动加载文件 | 注入状态 |
|---|---|---|
| Claude Code | `~/.claude/CLAUDE.md` | |
| Codex | `~/.codex/AGENTS.md` | |
| ZCode | `~/.zcode/AGENTS.md` | |
| DSH Desktop | `~/.dsh/AGENTS.md` | |
| WorkBuddy | `~/.workbuddy/BOOTSTRAP.md` | |
| AutoClaw / 其他 | 平台记忆卡 | |

**注入段模板**（各接入点统一用 `injection/inject-universal.md`，含 `[mem-check]` 自检指令）。

## 四、变更日志（仅追加）

- ____-__-__ 建表
