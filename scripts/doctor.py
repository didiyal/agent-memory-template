# -*- coding: utf-8 -*-
r"""doctor.py — 记忆库体检通用引擎（模板版）

从一套实战 60+ 项体检脚本提炼的**参数化通用引擎**。本机专属的拓扑断言
（硬编码路径 / 人名 / 敏感词表 / 平台哈希）已全部剔除，改为配置驱动。

用法：
  python scripts/doctor.py --root <记忆库根目录>              # 体检并写报告到 <root>/lint/<日期>.md
  python scripts/doctor.py --root <记忆库根目录> --no-write  # 只打印（dry_run）
  python scripts/doctor.py --root <记忆库根目录> --config doctor.config.json

八类检查：
  1 失效指针        2 孤儿页          3 registry 与目录一致   4 frontmatter 完整性
  5 verified_at     6 review_needed   7 矛盾标记             8 镜像与权威一致

零第三方依赖（仅标准库），Python 3.8+ 可直接跑。

纪律：
  - 只出报告不动文件；FAIL 项修复需人确认
  - 退出码 0 = 全 PASS；1 = 有 FAIL（定时任务里属正常结果）
  - **任何「提取后判断」的检查都带空集自检**——提取数为 0 时 FAIL 而非 PASS
    （空集 PASS 是最危险的假阳性模式）
"""
import os
import re
import sys
import io
import json
import glob
import datetime
import argparse

# 强制 UTF-8 输出（Windows 控制台默认 GBK 会让中文报告乱码）
try:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
except AttributeError:      # 非 Windows / 已被包装
    pass

CHECKS = []


def chk(name):
    """装饰器：注册一项检查。fn 返回 (ok: bool, detail: str)。"""
    def deco(fn):
        CHECKS.append((name, fn))
        return fn
    return deco


def read(p):
    with open(p, encoding='utf-8', errors='replace') as f:   # 容错：历史混编码不崩
        return f.read()


# ======================================================================
# 配置
# ======================================================================
DEFAULT_CONFIG = {
    # 域目录名（相对 root）
    "domains": ["people", "machine", "shared"],
    "hub_files": ["README.md", "registry.md", "log.md"],
    # 跳过检查的目录名（相对路径中包含即跳过）
    "skip_dirs": ["lint", ".git"],
    # 跳过失效指针检查的目录（时点快照，其中的路径非活指针）
    "snapshot_dirs": ["research"],
    # 跳过失效指针检查的文件名（append-only 历史）
    "snapshot_files": ["log.md"],
    # frontmatter 必填字段
    "frontmatter_required": ["owner", "domain", "type", "access", "created", "updated"],
    # frontmatter 豁免（文件名或相对路径包含即跳过）——模板页/说明页/注入段/骨架页本就不带 frontmatter
    "frontmatter_exempt": ["README", "lint-checklist", "设计说明", "inject-", "PROJECT-CONTRACT",
                           "SCHEMA-", "sources-map", "并发协议", "定时任务契约", "方法论与拒绝清单",
                           "templates", "current.md", "index.md", "known-pitfalls"],
    # 机器域必填 verified_at（按目录名判断）
    "machine_dir": "machine",
    # verified_at 新鲜度阈值（天）
    "verified_max_age": 30,
    # verified_at 豁免（文件名包含即跳过，如复盘报告类 / 模板骨架页）
    "verified_exempt": ["quality-review", "README", "known-pitfalls"],
    # review_needed 超期阈值（天）
    "review_max_age": 14,
    # 矛盾标记词
    "conflict_words": ["未裁决", "待裁决", "CONFLICT"],
    # 矛盾标记的免责上下文（含这些词的行不算）
    # 含清单/文档自身对检查项的说明行（"矛盾标记扫描"这类标题句）
    "conflict_exempt": ["无未裁决", "[PASS]", "review_needed", "超期未裁决",
                        "矛盾标记扫描", "矛盾标记词", "conflict_words"],
    # 孤儿页豁免（这些文件名不参与孤儿判定）
    "orphan_exempt": ["README", "index", "sources-map"],
    # 镜像一致性：[{mirror: 相对root, authority: 绝对或相对root, optional: bool}]
    "mirrors": [],
    # 失效指针：占位模板特征（命中即不算活指针）
    # 含说明性举例（如讲 expand 机制时写 `C:\Program → C:\Program Files`），非真实指针
    "pointer_placeholders": ["<", ">", "*", "slug", "YYYY", "MM-DD", "NN", "...",
                             "C:\\Program", "D:\\path", "D:\\dir"],
    # 模板态：库内以占位符为主（未初始化的模板仓库），空集类检查降级为 PASS 并提示
    # 初始化后（占位符被替换）doctor 会因真实内容自动恢复正常判定
    "template_mode": False,
}

# registry 路径提取：叙述性历史引用的免责词（含这些词的行内路径不算活指针）
NARRATIVE_EXEMPT = ("原路径已不存在", "已不存在", "原「", "旧路径", "已迁移", "归组迁移", "已归档")


def load_config(root, cfg_path):
    cfg = dict(DEFAULT_CONFIG)
    if cfg_path and os.path.isfile(cfg_path):
        try:
            user = json.loads(read(cfg_path))
            cfg.update(user)
        except Exception as e:
            print('[WARN] 配置文件解析失败，使用默认配置：%r' % e)
    # 相对 root 的镜像路径归一
    norm = []
    for m in cfg.get("mirrors", []):
        mm = dict(m)
        for k in ("mirror", "authority"):
            v = mm.get(k, "")
            if v and not os.path.isabs(v):
                mm[k] = os.path.join(root, v)
        norm.append(mm)
    cfg["mirrors"] = norm
    # 模板态自动探测：根 README 仍含未替换占位符 → 视为未初始化模板
    if not cfg.get("template_mode"):
        rp = os.path.join(root, "README.md")
        if os.path.exists(rp) and ('{{ROOT}}' in read(rp) or '【姓名】' in read(rp)):
            cfg["template_mode"] = True
            print('[INFO] 检测到未初始化模板（README 仍含占位符）→ 模板态：空集类检查降级为提示')
    return cfg


# ======================================================================
# 通用遍历
# ======================================================================
def iter_md(root, cfg, skip_extra=()):
    """遍历库内 .md（跳过 skip_dirs / skip_extra 目录）。"""
    skip = set(cfg["skip_dirs"]) | set(skip_extra)
    for p in glob.glob(os.path.join(root, '**', '*.md'), recursive=True):
        rel = os.path.relpath(p, root)
        parts = rel.split(os.sep)
        if any(x in parts for x in skip):
            continue
        yield p, rel


def parse_frontmatter(text):
    """返回 (字段 dict, 是否存在 frontmatter)。只认文件开头的 --- 块。"""
    if not text.lstrip().startswith('---'):
        return {}, False
    lines = text.splitlines()
    start = next((i for i, l in enumerate(lines) if l.strip() == '---'), None)
    if start is None:
        return {}, False
    fields = {}
    for l in lines[start + 1:]:
        if l.strip() == '---':
            break
        m = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(.*)$', l)
        if m:
            fields[m.group(1)] = m.group(2).strip()
    return fields, True


# ======================================================================
# 1. 失效指针
# ======================================================================
def _dead_pointers(root, cfg):
    HARD = '`」』】|，。；“”\'"（）'        # 句读/引号：真实路径里不会出现
    SOFT = HARD + ')('                     # ASCII 括号可能出现在真实路径（Program Files (x86)），只软切
    SKIP = tuple(cfg["pointer_placeholders"])
    dead, seen = [], set()

    def cut(x, stops):
        x = x.replace('\\\\', '\\')
        m = re.search('[' + re.escape(stops) + ']', x)
        if m:
            x = x[:m.start()]
        return x.rstrip('\\').strip().strip('\'"')

    def expand(x):
        # 含空格路径逐段补全：C:\Program → C:\Program Files → C:\Program Files (x86)
        out, acc = [], ''
        for seg in x.split(' '):
            if not seg:
                continue
            acc = (acc + ' ' + seg) if acc else seg
            out.append(acc.rstrip('\\').strip().strip('\'"'))
        return out

    for p, rel in iter_md(root, cfg):
        if os.path.basename(p) in cfg["snapshot_files"]:
            continue                              # append-only 历史不复检
        if any(d in rel.split(os.sep) for d in cfg["snapshot_dirs"]):
            continue                              # 时点快照，其中路径非活指针
        raw = read(p)
        blocks = re.findall(r'```.*?\n(.*?)```', raw, flags=re.S)   # 围栏代码块单独取
        prose = re.sub(r'```.*?```', '', raw, flags=re.S)           # 去掉围栏，防反引号配对错位
        cands_src = re.findall(r'`([^`]+)`', prose) + [ln for b in blocks for ln in b.split('\n')]
        for bt in cands_src:
            for m in re.finditer(r'[A-Za-z]:\\', bt):
                rest = bt[m.start():]
                mm = re.match(r'[A-Za-z]:\\[^\s]*', rest)
                if not mm:
                    continue
                short = cut(mm.group(0), SOFT)
                cands = []
                for c in [short] + expand(cut(rest, HARD)) + expand(cut(rest, SOFT)):
                    if c and not any(x in c for x in SKIP) and c not in cands:
                        cands.append(c)
                if not cands:
                    continue
                if cands[0] not in seen:
                    seen.add(cands[0])
                if any(os.path.exists(c) for c in cands):
                    continue
                if cands[0] not in dead:
                    dead.append(cands[0])
    if not seen:
        if cfg.get("template_mode"):
            return True, '模板态：库内无绝对路径（占位待填）'
        return False, '未提取到任何路径——失效指针检查失效或库内无绝对路径（防空集假阳性）'
    return (not dead), ('反引号指针全部有效（%d 个）' % len(seen) if not dead
                        else '%d 个失效：%s' % (len(dead), '；'.join(dead)))


# ======================================================================
# 2. 孤儿页
# ======================================================================
def _orphans(root, cfg):
    hubs = cfg["hub_files"]
    exempt = set(cfg["orphan_exempt"])
    pages = [p for p, _ in iter_md(root, cfg) if os.path.basename(p) not in hubs]
    orphans = []
    for p in pages:
        stem = os.path.splitext(os.path.basename(p))[0]
        if stem in exempt:
            continue
        found = any((q != p and stem in read(q)) for q in pages)
        if not found:
            found = any(stem in read(os.path.join(root, h))
                        for h in hubs if os.path.exists(os.path.join(root, h)))
        if not found:
            orphans.append(os.path.relpath(p, root))
    if not pages:
        return False, '未扫到任何页面——目录结构异常（防空集假阳性）'
    return (not orphans), ('无孤儿页（扫 %d 页）' % len(pages) if not orphans
                           else '孤儿 %d：%s' % (len(orphans), '；'.join(orphans[:3])))


# ======================================================================
# 3. registry 与目录一致
# ======================================================================
def _registry_consistent(root, cfg):
    regp = os.path.join(root, 'registry.md')
    if not os.path.exists(regp):
        return False, 'registry.md 缺失'
    reg = read(regp)
    unreg = []
    for d in cfg["domains"]:
        base = os.path.join(root, d)
        if not os.path.isdir(base):
            continue
        for p in glob.glob(os.path.join(base, '**', '*.md'), recursive=True):
            if any(x in os.path.relpath(p, root).split(os.sep) for x in cfg["skip_dirs"]):
                continue
            name = os.path.splitext(os.path.basename(p))[0]
            if name == 'README':
                continue
            rel = os.path.relpath(p, root)
            if name not in reg and rel not in reg:
                unreg.append(rel)
    return (not unreg), ('域内页面均有登记' if not unreg
                         else '未登记 %d：%s' % (len(unreg), '；'.join(unreg[:3])))


def _registry_paths(root, cfg):
    """registry 内登记的路径是否真实存在。

    2026-12-15 教训：正则转义错误（要求双反斜杠、实际单反斜杠）导致提取数恒为 0，
    长期恒返回「0 条路径全部存在」——本实现①单反斜杠 ②多来源 ③空集自检。
    """
    regp = os.path.join(root, 'registry.md')
    if not os.path.exists(regp):
        return False, 'registry.md 缺失'
    t = read(regp)
    paths = re.findall(r'`([A-Za-z]:\\[^`]+)`', t)                       # 反引号内
    paths += re.findall(r'([A-Za-z]:\\[^|\s`（）()，、；：]+)', t)          # 裸路径（表格单元格/正文）
    clean = []
    for p in paths:
        p = p.strip().rstrip('\\').strip()
        p = re.split(r'（|\(|，|、|；|：', p)[0].strip()
        if any(x in p for x in cfg["pointer_placeholders"]):
            continue
        p = p.rstrip('。，、；：')
        if len(p) > 3 and p not in clean:
            clean.append(p)
    # 排除「叙述性历史引用」——明写"原路径已不存在/已迁移"的属变更留痕非活指针
    keep = []
    for p in clean:
        ctx = next((ln for ln in t.splitlines() if p in ln), '')
        if any(k in ctx for k in NARRATIVE_EXEMPT):
            continue
        keep.append(p)
    clean = keep
    if not clean:
        if cfg.get("template_mode"):
            return True, '模板态：registry 尚无真实路径（占位待填）'
        return False, '未提取到任何路径——正则失效或 registry 格式变更（防空集假阳性）'
    missing = [p for p in clean if not os.path.exists(p)]
    return (not missing), ('%d 条路径全部存在' % len(clean) if not missing
                           else '%d/%d 缺失：%s' % (len(missing), len(clean), '；'.join(missing[:3])))


# ======================================================================
# 4. frontmatter 完整性
# ======================================================================
def _frontmatter(root, cfg):
    req = cfg["frontmatter_required"]
    exempt = tuple(cfg["frontmatter_exempt"])
    bad, total = [], 0
    for p, rel in iter_md(root, cfg):
        if os.path.basename(p) in cfg["hub_files"]:
            continue                       # 宪法/registry/log 不带 frontmatter
        if any(x in os.path.basename(p) or x in rel for x in exempt):
            continue                       # 模板页/说明页/注入段/骨架页不带 frontmatter
        total += 1
        fields, has = parse_frontmatter(read(p))
        if not has:
            bad.append('%s（无 frontmatter）' % rel)
            continue
        miss = [k for k in req if k not in fields]
        if miss:
            bad.append('%s（缺 %s）' % (rel, ','.join(miss)))
    if total == 0:
        if cfg.get("template_mode"):
            return True, '模板态：未扫到需 frontmatter 的主题页（初始化后启用）'
        return False, '未扫到任何主题页——目录结构异常（防空集假阳性）'
    return (not bad), ('%d 页 frontmatter 齐全' % total if not bad
                       else '%d/%d 页不合格：%s' % (len(bad), total, '；'.join(bad[:3])))


# ======================================================================
# 5. verified_at 新鲜度
# ======================================================================
def _verified_at(root, cfg):
    base = os.path.join(root, cfg["machine_dir"])
    if not os.path.isdir(base):
        return True, '无机器域目录，跳过'
    exempt = tuple(cfg["verified_exempt"])
    maxage = cfg["verified_max_age"]
    stale, ok_n = [], 0
    for p in glob.glob(os.path.join(base, '**', '*.md'), recursive=True):
        name = os.path.basename(p)
        if name == 'README.md' or any(x in name for x in exempt):
            continue
        rel = os.path.relpath(p, root)
        m = re.search(r'verified_at:\s*(\d{4}-\d{2}-\d{2})', read(p))
        if not m:
            stale.append('%s（无 verified_at）' % rel)
            continue
        try:
            age = (datetime.date.today() - datetime.date.fromisoformat(m.group(1))).days
        except ValueError:
            stale.append('%s（日期格式错）' % rel)
            continue
        if age > maxage:
            stale.append('%s（%s，%d 天）' % (rel, m.group(1), age))
        else:
            ok_n += 1
    if ok_n == 0 and not stale:
        if cfg.get("template_mode"):
            return True, '模板态：机器域无带 verified_at 的页（骨架待填）'
        return False, '机器域无任何带 verified_at 的页面（防空集假阳性）'
    return (not stale), ('%d 页在 %d 天内' % (ok_n, maxage) if not stale
                         else '%d 页超期/异常：%s' % (len(stale), '；'.join(stale[:3])))


# ======================================================================
# 6. review_needed 超期
# ======================================================================
def _review_needed(root, cfg):
    maxage = cfg["review_max_age"]
    overdue = []
    for p, rel in iter_md(root, cfg):
        if os.path.basename(p) in cfg["snapshot_files"]:
            continue
        t = read(p)
        # 只认行首显式标记，正文提及该词不算（误报修正）
        if not re.search(r'(?m)^\s*review_needed\s*[:：]\s*(?:true|1|真)\s*$', t):
            continue
        dates = re.findall(r'(\d{4}-\d{2}-\d{2})', t)
        if dates:
            latest = max(dates)
            try:
                age = (datetime.date.today() - datetime.date.fromisoformat(latest)).days
            except ValueError:
                overdue.append('%s（日期格式错）' % rel)
                continue
            if age > maxage:
                overdue.append('%s（%s，%d 天）' % (rel, latest, age))
        else:
            overdue.append('%s（无日期）' % rel)
    return (not overdue), ('无超期 review_needed' if not overdue
                           else '超期 %d：%s' % (len(overdue), '；'.join(overdue[:3])))


# ======================================================================
# 7. 矛盾标记
# ======================================================================
def _conflicts(root, cfg):
    words = cfg["conflict_words"]
    exempt = cfg["conflict_exempt"]
    hits = []
    for p, rel in iter_md(root, cfg):
        if os.path.basename(p) in cfg["snapshot_files"]:
            continue
        for i, line in enumerate(read(p).splitlines(), 1):
            if any(x in line for x in exempt):
                continue
            if re.search('|'.join(re.escape(w) for w in words), line):
                hits.append('%s:%d' % (rel, i))
    return (not hits), ('无未裁决矛盾标记' if not hits
                        else '发现 %d 处：%s' % (len(hits), '；'.join(hits[:3])))


# ======================================================================
# 8. 镜像与权威一致
# ======================================================================
def _mirrors(root, cfg):
    mirrors = cfg["mirrors"]
    if not mirrors:
        return True, '未配置镜像（config.mirrors 为空）'
    bad = []
    for m in mirrors:
        mp, ap = m.get("mirror", ""), m.get("authority", "")
        if not mp or not ap:
            bad.append('镜像配置缺 mirror/authority 键')
            continue
        if not os.path.isdir(ap):
            if m.get("optional"):
                continue
            bad.append('权威目录不存在：%s' % ap)
            continue
        if not os.path.isdir(mp):
            if m.get("optional"):
                continue
            bad.append('镜像目录不存在：%s' % mp)
            continue
        auth_files = {os.path.relpath(x, ap) for x in glob.glob(os.path.join(ap, '**', '*.md'), recursive=True)}
        mirr_files = {os.path.relpath(x, mp) for x in glob.glob(os.path.join(mp, '**', '*.md'), recursive=True)}
        only_auth = sorted(auth_files - mirr_files)
        only_mirr = sorted(mirr_files - auth_files)
        if only_auth:
            bad.append('%s 缺 %d 个文件（如 %s）' % (os.path.basename(mp), len(only_auth), only_auth[0]))
        if only_mirr:
            bad.append('%s 多 %d 个文件（如 %s）' % (os.path.basename(mp), len(only_mirr), only_mirr[0]))
    return (not bad), ('%d 组镜像一致' % len(mirrors) if not bad else '；'.join(bad[:3]))


# ======================================================================
# 注册（按顺序执行）
# ======================================================================
def register(root, cfg):
    CHECKS.clear()
    CHECKS.append(('失效指针（全库路径引用）', lambda: _dead_pointers(root, cfg)))
    CHECKS.append(('孤儿页（未被任何页引用）', lambda: _orphans(root, cfg)))
    CHECKS.append(('registry 与目录一致（未登记新页）', lambda: _registry_consistent(root, cfg)))
    CHECKS.append(('registry 登记路径全部存在', lambda: _registry_paths(root, cfg)))
    CHECKS.append(('frontmatter 必填字段齐全', lambda: _frontmatter(root, cfg)))
    CHECKS.append(('verified_at 新鲜度（机器域）', lambda: _verified_at(root, cfg)))
    CHECKS.append(('review_needed 超期检查', lambda: _review_needed(root, cfg)))
    CHECKS.append(('无未裁决矛盾标记', lambda: _conflicts(root, cfg)))
    CHECKS.append(('镜像与权威一致', lambda: _mirrors(root, cfg)))


# ======================================================================
# main
# ======================================================================
def main():
    ap = argparse.ArgumentParser(description='记忆库体检引擎（模板版）')
    ap.add_argument('--root', required=True, help='记忆库根目录')
    ap.add_argument('--config', help='配置文件路径（默认找 <root>/doctor.config.json）')
    ap.add_argument('--no-write', action='store_true', help='只打印不写报告（dry_run）')
    a = ap.parse_args()

    root = os.path.abspath(a.root)
    if not os.path.isdir(root):
        print('[ERROR] root 不存在：%s' % root)
        sys.exit(2)

    cfg_path = a.config or os.path.join(root, 'doctor.config.json')
    cfg = load_config(root, cfg_path)
    register(root, cfg)

    results = []
    npass = nfail = 0
    for name, fn in CHECKS:
        try:
            ok, detail = fn()
        except Exception as e:
            ok, detail = False, ('异常: %r' % e)[:200]      # 截断防输出爆炸
        results.append((name, ok, detail))
        if ok:
            npass += 1
        else:
            nfail += 1
        print(('[PASS] ' if ok else '[FAIL] ') + name + ((' — ' + detail) if detail else ''))

    today = datetime.date.today().isoformat()
    print('\n结果: %d PASS / %d FAIL（共 %d 项）' % (npass, nfail, npass + nfail))

    if not a.no_write:
        d = os.path.join(root, 'lint')
        os.makedirs(d, exist_ok=True)
        lines = ['# lint / doctor 报告 — ' + today, '',
                 '> 模板 doctor.py 自动生成。范围：%s。结果：%d PASS / %d FAIL。' % (root, npass, nfail), '',
                 '> 人工补充项见 `lint-checklist.md` §二（脚本查不了的语义漂移）。', '']
        for name, ok, detail in results:
            lines.append(('[PASS] ' if ok else '[FAIL] ') + name + ((' — ' + detail) if detail else ''))
        lines.append('')
        out = os.path.join(d, today + '.md')
        with open(out, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
        print('报告: ' + out)

    sys.exit(0 if nfail == 0 else 1)


if __name__ == '__main__':
    main()
