# Agent Memory Template — 跨 Agent 记忆总库模板

> 远程仓库：https://github.com/didiyal/agent-memory-template（公开）｜本机：{{ROOT}}
> 用途：为任何「一人 + 一台机器 + 多个 AI 工具」的环境，一键搭建跨 Agent 共享的记忆总库。
> 本模板 = 一套已验证的记忆机制抽象（2026-10-20 初版；2026-12-15 技术审查轮同步）。
> 自举入口：任何新 Agent 接管本库时，第一件事 = 通读本文件。

## 一、设计原则（16 条，实践验证）

**基础 12 条**

1. 唯一自举入口（本文件）；2. 纯 Markdown + 文件夹 + Git，零私有格式；3. 判定四问落位；
4. 失效不删除（_archive + superseded_by + log 仅追加）；5. 矛盾不覆盖（review_needed）；
6. frontmatter 最小集（见 §四）；7. 机器事实带 verified_at，超 30 天先核验再执行；8. Git commit = 同步单元，镜像只增量永不回灌；
9. 注入指针段进各 Agent 自动加载文件；10. lint 定期（脚本自动 + 清单人工）；11. 冷启动验收（新会话答对 N 题）；
12. 项目层用轻量契约型（project-lite/PROJECT-CONTRACT.md，"改文件=改行为"）。

**2026-12-15 审查轮增补 4 条**

13. **ADD-only 追加纪律**：记忆事实条目只追加不覆写——纠错 = 旧段标 superseded_by + 新增修正段；禁止原地改写历史事实段。
    **例外（重要）**：**路径类引用属引用维护非事实改写**，允许锚定 Edit 就地替换为活路径，事实内容一字不动。
    理由：失效指针检查要求库内路径全部有效，而追加的更正段天然要复述旧死路径——二者互斥（2026-12-15 实测踩中两次）。
    过期信息靠 frontmatter 时间 + git 历史在检索时降权，**不物理删除**。
14. **三层生命周期**：L1 工作笔记（项目区，天颗粒度·可膨胀）→ L2 里程碑摘要（log.md，仅追加）→ L3 长期画像（人域/机器域主题页，慢变定版）。
    晋升规则：L1 在里程碑/收尾时蒸馏进 L2；跨项目仍为真的慢变结论经判定四问晋升 L3；**反向不回流**（L3 不复制回 L1/L2，只指针）。
15. **并发单写者 + 锚定 Edit**：同一文件同一时刻只一个会话在写；改文件 = 先读后锚定小改，禁凭记忆全文重写；
    冲突时后 commit 者负责合并；后台整理类子代理如需并发改记忆，用 git worktree 各自检出（详见 `docs/并发协议.md`）。
16. **平台记忆卡是可插拔应急层**：部分平台（如 AutoClaw）提供每会话自动注入的记忆卡，它**不是权威**——总库是权威、卡片是缓存；
    重要纠错两边同步，日常增量以总库为准。宪法必须显式定义或显式排除这一层，不得放任其成为"事实上的第零层却无定义"。

## 二、目录结构

```text
{{ROOT}}\
├── README.md                ← 宪法（本文件，唯一入口）
├── registry.md              ← 域+项目区注册表（派生缓存，可重建）
├── log.md                   ← 变更日志（仅追加，一行一事）
├── people\                  ← 人的域（一人一目录：profile/experiences/style/preferences）
├── machine\                 ← 机器域（system/known-pitfalls/automation-inventory，verified_at 强制）
├── shared\                  ← 共享方法论与调研
├── lint\                    ← 体检报告（doctor.py 产出，按 lint-checklist.md 补人工项）
├── project-lite\            ← 项目层模板（轻量契约型 PROJECT-CONTRACT.md / llm-wiki 型 SCHEMA-llmwiki.md + wiki\）
├── injection\               ← 各 AI 工具自动加载注入段（Claude Code/Codex/ZCode/DSH/WorkBuddy/AutoClaw）
├── scripts\                 ← doctor.py 体检引擎 + init_template.py 初始化
└── docs\                    ← 设计说明 / 并发协议 / 定时任务契约 / 方法论与拒绝清单
```

## 三、判定四问（新事实写到哪）

1. 换个项目还为真吗（人的事实/经历/风格/偏好）→ people\<人>\
2. 只在本项目为真吗 → 留该项目（轻量契约型或 llm-wiki 型），本表 registry 登记
3. 关于机器/软件/自动化 → machine\
4. 高频变化 → 留项目域；个人域只收慢变事实

附：关于另一个人的 → 写他的域，这边只留指针（不存副本）。

**落位补充**：易移动的产出物（交接包/导出目录/临时工作区）**引用时写「见 registry §二 行N」而非硬编码绝对路径**——归档移动会让指针失效（2026-12-15 实测教训）。

## 四、frontmatter 规范（每文件必带）

以本表 9 字段为**基线**；llm-wiki 型页面可加 `tags` 作扩展（见 `project-lite/SCHEMA-llmwiki.md`）。

| 字段 | 必填 | 说明 |
|---|---|---|
| owner | 是 | 事实归属：<人名代号> / machine / shared |
| domain | 是 | people / machine / shared |
| type | 是 | 页面类型枚举——**参数化自定义**（本模板不给死值；常见：profile / experiences / style / preferences / system / agent-stack / methodology / research / 专项盘点类）。新增 type 先在本表登记 |
| access | 是 | private（仅本人+本机 Agent）/ shared（全库可见） |
| created / updated | 是 | 日期 |
| verified_at | **机器域必填** | 最后核验日期；超 30 天未验证的机器事实，引用前必须先核验 |
| valid_from | 是 | 事实起始日（双时间轴的"有效时间"；git commit 历史 = "系统时间"） |
| valid_to / superseded_by | **按需** | 事实失效日 / 指向取代本页的新位置。**不强制填**——空字段是噪声；"失效不删除"靠 `_archive` + 追加 supersedes 段 + git 历史三件套实现 |
| source | 关键事实必填 | 来源指针（原文件路径/口述会话/实测日期）——每条事实可回答"谁在何时因何写入" |

**敏感分级**：`access` 两档之外，硬规则一条——**值不入库，只记位置**。密钥/密码/token/身份证号永不写入任何记忆文件，只写"存在哪个文件/哪个凭据管理器条目"。

## 五、明确不做（防走回头路）

- **平台级记忆方案整体引入**（Mem0 / MemOS / Hindsight / Supermemory 等）：个人单机千级文件用不到百万级记忆与亚秒检索；其基准数字全是厂商自报且互相矛盾
- **向量 / embedding 作为宪法依赖**：量级不到，grep + 索引页够用；将来最多 SQLite FTS 且**必须可删除重建**
- **常驻图数据库**（Neo4j / Qdrant 等）：违背"零私有格式 + 可迁移"；关联推理用 wiki-link + 链接索引页近似
- **云端记忆托管**：主权问题；自托管 git 保持完全自主，云后端最多作同步/备份附加选项
- **依赖任何框架内置记忆**（框架私有格式）：框架会死，文件不死
- **常驻后台整合守护进程**：对个人/少数人规模是过度工程，改为定期人工触发的 lint（先报告后动手）
- **写路径上的 LLM 管线**：LLM 环节集中在后台"蒸馏/整理"会话，写路径保持纯文件操作

## 六、注入（让总库进入各工具的自动加载）

把 `injection\inject-universal.md` 写入各工具的自动加载文件（`init_template.py --inject` 可自动完成）：

| 工具 | 自动加载文件 |
|---|---|
| Claude Code | `~/.claude/CLAUDE.md` |
| Codex | `~/.codex/AGENTS.md` |
| ZCode | `~/.zcode/AGENTS.md` |
| DSH Desktop | `~/.dsh/AGENTS.md` |
| WorkBuddy | `~/.workbuddy/BOOTSTRAP.md` |
| AutoClaw / 其他 | 平台记忆卡（memory 条目） |

**自检**：注入段含 `[mem-check]` 指令——新会话首轮回显本文件 MD5 前 8 位；**未回显 = 自动加载未生效，不得假装已加载**，当场告知用户。

## 七、lint（脚本自动 + 清单人工）

```bash
python scripts/doctor.py --root <记忆库根目录>            # 体检并写报告到 lint/<日期>.md
python scripts/doctor.py --root <记忆库根目录> --no-write # 只打印（dry_run）
```

- **自动项**（doctor.py，8 类）：失效指针 / 孤儿页 / registry 与目录一致 / registry 路径存在 / frontmatter 完整性 / verified_at 新鲜度 / review_needed 超期 / 矛盾标记 / 镜像与权威一致
- **人工项**（`lint-checklist.md` §二）：脚本查不了的语义漂移（决策断言冲突、口径漂移、对象是否已消亡、隐私复核等）
- **纪律**：只出报告不动文件；FAIL 项当次修复或记账，**修复需人确认**；全 PASS 仅记 log
- **节奏**：建议每三日一次 + 每次大施工收尾必跑；定时运行须遵守 `docs/定时任务契约.md`（只读总库、只写任务工作区）
- **退出码**：`0` = 全 PASS；`1` = 有 FAIL（定时任务里属正常，不算任务失败）；`2` = root 不存在
- **空集自检铁律**：任何「提取后判断」的检查，提取数为 0 时必须 FAIL 而非 PASS——空集 PASS 是最危险的假阳性模式
- **已知差异**：wiki 型页面用 6 字段集（`title/created/updated/type/tags/sources`），doctor 按 9 字段基线校验会判不合格——这是设计取舍，处理方式见 `project-lite/SCHEMA-llmwiki.md` §四
- **脱敏门禁**（公开仓库必跑）：`python scripts/check_desensitize.py .` 扫真实人名/IP/凭证/本机路径，零命中才可推送

## 八、裁剪指南（三种形态）

| 形态 | 何时用 | 取哪些件 |
|---|---|---|
| 总库型（本模板全量） | 一人多机多工具 | 全部 |
| 项目 llm-wiki 型 | 单项目深度知识 | `project-lite/SCHEMA-llmwiki.md` + `project-lite/wiki/`（四类页 + index + raw 指针地图） |
| 项目轻量契约型 | 普通项目/定时任务 | `project-lite/PROJECT-CONTRACT.md` 一个文件即可 |

## 九、使用生命周期（三步）

### 第 1 步 · 拉取
`git clone <远程仓库>` 到本机任意位置（克隆后的目录就是记忆库根目录 {{ROOT}}）。

### 第 2 步 · 初始化＋注入（脚本自动化）
```bash
python scripts/init_template.py --owner 你的姓名                  # 只初始化（替换占位符），不碰任何 Agent 配置
python scripts/init_template.py --owner 你的姓名 --inject --yes   # 初始化 + 注入各 Agent 自动加载层
python scripts/init_template.py --owner 你的姓名 --dry-run        # 预览注入目标，不写任何文件
```
- 初始化：替换全库 {{ROOT}}／【姓名】占位符；
- 注入（**必须显式 `--inject`**）：探测本机的 Claude Code／Codex／ZCode，把总库注入段写入各自的自动加载文件（已有内容先备份 .bak-时间戳；已含「记忆总库」段则跳过）；
- 非交互环境必须传 `--yes`，否则注入会**跳过而非猜测**用户意图；
- 更新 registry 接入点状态并 git commit。
- AutoClaw / DSH / WorkBuddy：把 `injection/inject-universal.md` 内容存为平台记忆卡或手动写入对应文件。

> 初始化完成后 doctor 会自动退出「模板态」（模板态下空集类检查降级为提示），开始真实校验。

### 第 3 步 · 多 Agent 共写演化（无需脚本，规则如下）
为什么注入到每个 Agent 的自动加载层？——**这样无论用哪个 Agent，只要开启会话，都自动带着记忆、也都能增量修改记忆**。演化规则：

1. **谁改谁提交**：任何 Agent 修改记忆文件后，当场 `git commit`（commit 信息带写入者身份）；
2. **只增量，不重写**：改文件＝锚定 Edit 小改；重写/删除前旧版进 _archive 并记 log；
3. **落位走判定四问**（§三）；个人事实进 people，项目事实进该项目，机器事实进 machine；
4. **log 追加一行**：每次有意义的变更（里程碑/纠错/新页面）在 log.md 追加一行；
5. **冲突**：同一文件两个 Agent 都改了——后 commit 者负责合并，以 git 为准（细则见 `docs/并发协议.md`）；
6. **平台记忆卡**：作为应急层与总库双写（重要纠错两边同步），日常增量以总库为准；
7. **lint 兜底**：定期跑 `scripts/doctor.py`，漂移会被抓出来。

## 十、验收

新机器 `git clone` 后，新 Agent 只凭本 README 能答对冷启动问题（人 3 题 / 机器 3 题 / 项目 3 题）= 合格。
开源界基准数字均为厂商自报且互相矛盾，**不作为任何决策依据**。
