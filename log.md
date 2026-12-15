# log — 变更日志（仅追加，一行一事）

> 格式：`- YYYY-MM-DD：内容。执行：<写入者标识>`
> 粒度：里程碑级（一次整理轮 / 一条定时任务出刊 / 一次纠错各占一条）。
> **纪律**：每轮改了主题页就必须在同轮追加一行；只改页不记 log = 下个会话不知道发生过什么。
> 逆序/乱序历史段**不重排**（仅追加原则，条目位置即写入痕迹）。

- ____-__-__ 建库（模板初始化）
- 2026-12-15 技术审查轮设计同步：①宪法条款补齐（ADD-only 含路径引用例外 / 三层生命周期 / 并发单写者 / 敏感分级 / 平台记忆卡定位 / frontmatter 规范表 / 明确不做清单）②`scripts/doctor.py` 通用引擎参数化入模板（8 类检查 + 空集自检 + 模板态自动探测）+ `doctor.config.example.json` + `scripts/README.md` ③`docs/` 三件（并发协议 / 定时任务契约 / 方法论与拒绝清单）④llm-wiki 骨架实体化（SCHEMA-llmwiki + wiki 四类页模板 + raw 指针地图 + _archive）⑤`scripts/check_desensitize.py` 公开仓库脱敏门禁 + `.gitignore` ⑥修 `init_template.py` 两处缺陷（语法损坏无法运行 / 不传 `--inject` 也探测并要写 Agent 配置）⑦registry 接入点补 DSH Desktop 与 WorkBuddy。验证：模板自举 8 PASS/1 FAIL（wiki 字段集差异，已文档化）/ 指向真实总库 9 PASS/0 FAIL / 脱敏门禁零命中 / 初始化链路通过。
