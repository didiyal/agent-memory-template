# scripts — 脚本

零第三方依赖，仅标准库，Python 3.8+。

## `init_template.py` — 初始化 + 注入（生命周期第 1-2 步）

```bash
python scripts/init_template.py --owner 你的姓名 --inject --yes
```

| 参数 | 作用 |
|---|---|
| `--owner` | 必填，替换全库 `【姓名】` 占位符 |
| `--inject` | 探测本机 Agent 自动加载文件并写入注入段（已有内容先备份 `.bak-<时间戳>`；已含「记忆总库」段则跳过） |
| `--yes` | 跳过确认（不带 `--inject` 时不会碰任何 Agent 配置文件） |

第 1 步替换全库 `{{ROOT}}` / `【姓名】` 占位符；第 2 步注入；第 3 步更新 registry 接入点状态 + `git commit`。
**第 3 步之后的共写演化不需要脚本**——规则见根 README §九。

## `doctor.py` — 体检引擎

```bash
python scripts/doctor.py --root <记忆库根目录>               # 体检并写报告到 <root>/lint/<日期>.md
python scripts/doctor.py --root <记忆库根目录> --no-write   # 只打印（dry_run）
python scripts/doctor.py --root <记忆库根目录> --config <配置文件>
```

八类检查：失效指针 / 孤儿页 / registry 与目录一致 / registry 路径存在 / frontmatter 完整性 / verified_at 新鲜度 / review_needed 超期 / 矛盾标记 / 镜像与权威一致。

**退出码**：`0` = 全 PASS；`1` = 有 FAIL；`2` = root 不存在。定时任务里 FAIL 属正常结果，不算任务失败。

### 配置

默认找 `<root>/doctor.config.json`；不存在时用内置默认值。示例见 `doctor.config.example.json`。
**`doctor.config.json` 已 gitignore**（本地私有配置不入库），要共享的配置写进 example 文件。

### 纪律

- **只出报告不动文件**；FAIL 项修复需人确认。
- **人工补充项**（语义冲突、口径漂移、对象是否已消亡等脚本查不了的）见根目录 `lint-checklist.md` §二。
- 定时运行须遵守 `docs/定时任务契约.md`（只读总库、只写任务工作区）。

### ⚠️ 实现铁律：空集自检

任何「提取后判断」的检查，**提取数为 0 时必须返回 FAIL 而非 PASS**。

空集 PASS 是最危险的假阳性模式——实战中某路径校验因正则转义错误（要求双反斜杠、实际单反斜杠）提取数恒为 0，长期恒返回「0 条路径全部存在」，从未真正校验过任何一条路径，直到一次全量审查才发现。本模板所有检查都带空集自检。
