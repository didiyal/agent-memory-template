# machine — 机器域

每条机器事实带 `verified_at`（最后核验日期）；**超 30 天未验证，引用前必须先核验再执行**。

> 「控制任务失败的第一嫌疑 = 记忆过时，不是 Agent 笨。」

## 建议页面

| 页 | 回答什么 |
|---|---|
| `system.md` | 本机系统：OS/解释器/硬件/磁盘水位/关键路径 |
| `agent-stack.md` | Agent 与工具链：各 CLI 版本、调用入口、通道坑 |
| `known-pitfalls.md` | 坑册（**#编号制，仅追加**）：现象 / 根因 / 正确姿势 |
| `automation-inventory.md` | 自动化清单：定时任务 id、调度、工作区、契约文件 |
| `credentials-map.md` | 凭据**位置**地图（`access: private`）——**只记位置与风险，值永不入库** |
| `server-side.md` | 远程服务器侧：连接通道、生产红线、服务拓扑 |

## 纪律

- **坑册仅追加**：新坑加新编号，不改旧条（旧条被推翻时标 `superseded_by`）。
- **凭据只记位置**：密钥/密码/token 永不写入任何记忆文件，只写"在哪个文件 / 哪个凭据管理器条目"；发现明文凭证入库 = 立即清除并记坑册。
- **路径用稳定入口**：会自动升级的软件（浏览器/CLI）不要写死版本号目录，用 `Current` 之类的稳定入口——按版本写死的路径会周期性失效。
- **对象消亡标 `valid_to`**：服务器到期/软件卸载/项目交接后，事实已不成立，此时标 `valid_to` 并在正文说明，不要靠反复核验维持（宪法缺"对象已消亡"出口，靠字段表达）。

## frontmatter

字段集见根 `README.md` §四。**`verified_at` 机器域必填**（doctor 强制检查，超 30 天 FAIL）。

`type` 枚举（按库自定义，登记在此）：`system` / `agent-stack` / `server-side` / `known-pitfalls` / `automation-inventory` / `credentials-map` / `methodology` / `quality-review`（复盘类，可豁免 verified_at） / <专项盘点类>

## 坑册格式

| # | 日期 | 坑 | 正确姿势 |
|---|---|---|---|
| 1 | YYYY-MM-DD | 现象描述 | 根因 + 配方 |

> 跨项目通用的坑进本域；仅本项目为真的坑留项目域（判定四问第 2 条）。
