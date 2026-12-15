# -*- coding: utf-8 -*-
"""脱敏门禁：扫描模板仓库是否残留真实人名 / IP / 凭证指针 / 平台哈希 / 本机绝对路径。
用法：python check_desensitize.py [模板根目录]
退出码 0 = 零命中（通过）；1 = 有命中（不通过）
"""
import io, os, re, sys, glob

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
EXT = ('.md', '.py', '.json', '.txt', '.yml', '.yaml')
SKIP_DIRS = {'.git', '__pycache__', 'lint'}

# 禁止出现的模式（公开仓库门禁）
# 注意：模式表本身含敏感词样，故本文件自我豁免（见 SELF_EXEMPT）
PATTERNS = {
    '真实人名': r'刘迪龙|黄灏宇|刘齐炫|周润|翟琳|杨浔波|熊可|刘岩松|刘绍平|刘贝|吴越|邓董粲',
    '服务器IP': r'\b(?:47\.112|8\.148|192\.168|172\.16)\.\d{1,3}\.\d{1,3}\b',
    '平台项目哈希': r'project-[0-9a-f]{8,}',
    '手机号/QQ/邮箱': r'\b1[3-9]\d{9}\b|\b\d{8,10}@qq\.com\b',
    '本机绝对路径': r'[A-Za-z]:\\(?:AgentMemory|桌面|Projects|Users\\Administrator)',
    'GitHub账号': r'didiyal|didyal',
    '明文密钥特征': r'sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}',
    '主机名/内网主机': r'openclaw0[1-6]|shiwujie|ThinkClaw',
}

# 自我豁免：门禁脚本的模式表必然含敏感词样；README 顶部的远程仓库地址是模板自身的公开信息
SELF_EXEMPT = {
    os.path.normpath('scripts/check_desensitize.py'): None,          # 全部豁免
    os.path.normpath('README.md'): {'GitHub账号'},                    # 仅豁免仓库地址行
}

hits = []
scanned = 0
for p in glob.glob(os.path.join(ROOT, '**', '*'), recursive=True):
    if not os.path.isfile(p):
        continue
    rel = os.path.relpath(p, ROOT)
    if any(x in rel.split(os.sep) for x in SKIP_DIRS):
        continue
    if not p.endswith(EXT) and os.path.basename(p) != '.gitignore':
        continue
    scanned += 1
    try:
        t = io.open(p, encoding='utf-8', errors='replace').read()
    except Exception as e:
        print('[WARN] 读取失败 %s: %r' % (rel, e))
        continue
    exempt = SELF_EXEMPT.get(os.path.normpath(rel))
    if exempt is None and os.path.normpath(rel) in SELF_EXEMPT:
        continue                                   # 整文件豁免
    for name, pat in PATTERNS.items():
        if exempt and name in exempt:
            continue                               # 该文件对该类模式豁免
        for m in re.finditer(pat, t):
            line_no = t[:m.start()].count('\n') + 1
            hits.append((rel, line_no, name, m.group(0)[:40]))

print('扫描 %d 个文件' % scanned)
if hits:
    print('\n❌ 脱敏门禁不通过，命中 %d 处：' % len(hits))
    for rel, ln, name, val in hits[:40]:
        print('  [%s] %s:%d  %s' % (name, rel, ln, val))
    sys.exit(1)
else:
    print('\n✅ 脱敏门禁通过：零命中（%d 类模式）' % len(PATTERNS))
    sys.exit(0)
