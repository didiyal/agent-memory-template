# -*- coding: utf-8 -*-
"""init_template.py — 记忆机制模板初始化（生命周期第 1-2 步自动化）

用法（在本仓库克隆后的根目录运行）：
  python scripts/init_template.py --owner 你的姓名              # 只初始化（替换占位符），不碰任何 Agent 配置
  python scripts/init_template.py --owner 你的姓名 --inject --yes # 初始化 + 注入各 Agent 自动加载层
  python scripts/init_template.py --owner 你的姓名 --dry-run     # 预览注入目标，不写任何文件
可选：
  --inject   把注入段写入检测到的 Agent 自动加载文件（已有内容先备份 .bak-<时间戳>；已含「记忆总库」段则跳过）
  --dry-run  只预览注入目标与将写位置，不写任何文件（也不 commit）
  --yes      跳过确认（非交互环境必须传，否则注入会跳过而非猜测）

做什么：
  第 1 步 初始化：替换全库 {{ROOT}}（=本仓库根目录绝对路径）与【姓名】占位符。
  第 2 步 注入  ：探测 ~/.claude / ~/.codex / ~/.zcode，把注入段写入
                  CLAUDE.md / AGENTS.md（空则写入；有内容且未含"记忆总库"则追加；
                  已含则跳过）。原文件有内容时先备份 .bak-<时间戳>。
  第 3 步 记账  ：更新 registry 接入点状态；git commit "init: 记忆库初始化"。
第 3 步（共写演化）不需要脚本——规则见 README「多 Agent 共写演化」。
"""
import argparse, datetime, os, sys

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--owner", required=True, help="用户姓名（替换【姓名】）")
    ap.add_argument("--inject", action="store_true", help="把注入段写入检测到的 Agent 自动加载文件")
    ap.add_argument("--dry-run", action="store_true", help="只预览注入目标，不写入任何文件")
    ap.add_argument("--yes", action="store_true", help="跳过确认（非交互环境必须传）")
    a = ap.parse_args()

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    inject_block_path = os.path.join(root, "injection", "inject-universal.md")

    # ---- 第 1 步：初始化占位符 ----
    inject = open(inject_block_path, encoding="utf-8").read()
    n = 0
    for dirpath, dirs, files in os.walk(root):
        if ".git" in dirs:
            dirs.remove(".git")
        for fn in files:
            if not fn.endswith((".md", ".py")):
                continue
            p = os.path.join(dirpath, fn)
            t = open(p, encoding="utf-8").read()
            t2 = t.replace("{{ROOT}}", root).replace("【姓名】", a.owner)
            if t2 != t:
                open(p, "w", encoding="utf-8").write(t2)
                n += 1
    print(f"[init] 占位符替换：{n} 个文件（ROOT={root}，OWNER={a.owner}）")

    # ---- 第 2 步：注入各 Agent 自动加载层 ----
    # 2026-12-15 修：原逻辑 `os.path.isdir(...) or a.inject` 导致「不传 --inject 也探测到本机 Agent 并要写」，
    # 用户只想初始化却被问注入；且非交互环境 input() 直接 EOF 崩溃。
    # 改为：只有显式 --inject 才进入注入；--dry-run 可预览目标而不写。
    targets = []
    home = os.path.expanduser("~")
    if a.inject or a.dry_run:
        for name, rel in (("Claude Code", os.path.join(".claude", "CLAUDE.md")),
                          ("Codex", os.path.join(".codex", "AGENTS.md")),
                          ("ZCode", os.path.join(".zcode", "AGENTS.md"))):
            path = os.path.join(home, rel)
            if a.inject or os.path.isdir(os.path.dirname(path)):
                targets.append((name, path))
    block = open(inject_block_path, encoding="utf-8").read().replace("{{ROOT}}", root).replace("【姓名】", a.owner)

    results = []
    if not targets:
        print("[inject] 未传 --inject，跳过注入（之后可重跑：python scripts/init_template.py --owner %s --inject --yes）" % a.owner)
    else:
        print("[inject] 将写入以下自动加载文件（已有内容先备份 .bak-%s）：" % stamp)
        for name, path in targets:
            print("   -", name, "->", path)
        if a.dry_run:
            print("[inject] --dry-run：仅预览，未写入")
            targets = []
        else:
            go = a.yes
            if not go:
                try:
                    go = input("确认写入？[y/N] ").strip().lower() in ("y", "yes")
                except EOFError:
                    print("[inject] 非交互环境且未传 --yes → 跳过注入（不猜用户意图）")
                    go = False
            if not go:
                print("[inject] 已跳过（之后可重跑：python scripts/init_template.py --owner %s --inject --yes）" % a.owner)
                targets = []

    for name, path in targets:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        old = ""
        if os.path.isfile(path):
            old = open(path, encoding="utf-8", errors="replace").read()
            if old.strip():
                open(path + f".bak-{stamp}", "w", encoding="utf-8").write(old)
        if "记忆总库" in old:
            results.append((name, path, "已含记忆总库段，跳过"))
            continue
        sep = "\n\n" if old.strip() else ""
        open(path, "w", encoding="utf-8").write(
            (old.rstrip() + sep if old.strip() else "") + block + "\n")
        results.append((name, path, "已注入" + ("（原文件已备份）" if old.strip() else "")))
    for name, path, st in results:
        print(f"[inject] {name}: {st}")

    # ---- 第 3 步：registry 记账 + git commit ----
    reg = os.path.join(root, "registry.md")
    t = open(reg, encoding="utf-8").read()
    line = "- %s init：owner=%s；注入=%s" % (datetime.date.today().isoformat(), a.owner,
          "、".join(n for n, _, _ in results) if results else "未执行")
    t = t.rstrip() + "\n" + line + "\n"
    open(reg, "w", encoding="utf-8").write(t)
    if a.dry_run:
        print("[dry-run] registry 记账与 git commit 已跳过")
        return
    os.system('git -C "%s" add -A' % root)
    os.system('git -C "%s" commit -m "init: 记忆库初始化（owner=%s）"' % (root, a.owner))
    print("[done] 生命周期 1-2 完成。第 3 步＝正常使用：任何 Agent 开会话即可增量更新记忆（规则见 README）。")

if __name__ == "__main__":
    main()
