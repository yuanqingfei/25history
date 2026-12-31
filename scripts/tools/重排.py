"""传记正文按时间重排：先列出，人看过定次序，再由脚本照单移动引文行，不重抄原文。

用法（仓库根目录）：
    python3 scripts/tools/重排.py --筛              列出正文写到卒年之后仍有他卷两句以上者（多半次序有误）
    python3 scripts/tools/重排.py --列 编号…        给正文各条编号，附推得的公元年（=本条自带或本纪承接，~同段上文）
    python3 scripts/tools/重排.py --决定 决定.txt   照决定改写正文

决定文件：每人以“@编号”起，其后按行写
    #小标题           可省；写了就全部重写原有小标题
    3 1 2             本节各条的序号，依此次序
    x 4 5             移入“互见”（同事异载、只提到其名者）
    d 6               删去（与他条完全重复者）
只需小改者可不列全文次序，改用下列写法（可与 x、d 同用），未提到的照旧：
    > 38 前 37        把 38 移到 37 之前（“后”则移到其后；可写区间）
    - 小标题           去掉这个小标题
每条序号必须恰好出现一次，漏写或重写即报错，不改文件。改完照常跑 reanchor 等四步与回归。
"""
import functools
import glob
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, 'scripts')
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bodyline import parse_line
from corpus import juan_paras
from refs import resolve

_a = sys.argv
sys.argv = _a[:1] + ['--库']
src = (Path(__file__).resolve().parent / '生卒验算.py').read_text(encoding='utf-8').rsplit('\nmain(', 1)[0]
_g = {}
exec(compile(src, '生卒验算', 'exec'), _g)
sys.argv = _a
ERA, DATE, num, ad = _g['ERA'], _g['DATE'], _g['num'], _g['ad']
RANGE = {'后汉书': (22, 222), '三国志': (180, 285), '晋书': (235, 422), '汉书': (-210, 25), '史记': (-210, -85)}
JI = {('晋书', str(i)) for i in range(1, 11)} | {('三国志', str(i)) for i in (1, 2, 3, 4, 33, 47, 48)} | {('后汉书', x) for x in '1上 1下 2 3 4 5 6 7 8 9'.split()}


JIN = dict(zip('1 2 3 4 5 6 7 8 9 10'.split(), ((180, 251), (251, 265), (265, 290), (290, 307), (306, 317), (317, 326), (325, 345), (344, 371), (371, 396), (396, 420))))


def year(book, e, n, juan=''):
    lo, hi = JIN.get(juan) if book == '晋书' and juan in JIN else RANGE[book]
    k = num(n)
    for a, m in ERA[e]:
        if lo <= a <= hi and k <= m + 1:
            return a + k - 1, a


@functools.lru_cache(None)
def ji(book, juan):
    """本纪各段的公元年：承接上文年号。"""
    out, base, y = {}, None, None
    for i, p in enumerate(juan_paras(book, juan), 1):
        m = DATE.match(p) or (re.search(r'改元', p) and DATE.search(p))
        r = m and year(book, m[1], m[2], juan)
        if r:
            y, base = r
        else:
            m = re.match(r'([一二三四五六七八九十]{1,3})年', p)
            if m and base is not None:
                y = base + num(m[1]) - 1
        out[i] = y
    return out


def when(loc):
    b, j, p = loc.split('｜')[0].split('·')
    text = resolve(loc)[0]
    m = DATE.search(text[:40])
    if m and year(b, m[1], m[2], j):
        return f'={year(b, m[1], m[2], j)[0]}'
    p0 = int(p.split('-')[0])
    if (b, j) in JI:
        return f'={ji(b, j).get(p0)}'
    para = juan_paras(b, j)[p0 - 1]
    c = [m for m in DATE.finditer(para[:max(0, para.find(text[:12]))]) if year(b, m[1], m[2], j)]
    return f'~{year(b, c[-1][1], c[-1][2])[0]}' if c else ''


def files():
    return {re.search(r'^id: (\S+)', open(f, encoding='utf-8').read(400), re.M)[1]: f for f in glob.glob('人物/*/[!_]*.md')}


def split(f):
    """文件 → (正文前, [正文各行], 正文后)"""
    s = open(f, encoding='utf-8').read()
    a = s.index('<!-- 自动生成：结束 -->') + len('<!-- 自动生成：结束 -->')
    m = re.search(r'\n## ', s[a:])
    b = a + m.start() if m else len(s)
    return s[:a], [x for x in s[a:b].splitlines() if x.strip()], s[b:]


def sift():
    out = []
    for f in sorted(glob.glob('人物/*/[!_]*.md')):
        head = open(f, encoding='utf-8').read().split('---\n', 2)[1]
        m = re.search(r'\n  卒:\n(.*?)(?=\n\S|\Z)', head, re.S)
        de = m and re.findall(r'    - (\S+?·\S+?)·(\S+?)｜', m[1])
        if not de:
            continue
        L = [tuple(r[0].split('｜')[0].rsplit('·', 1)) for r in map(parse_line, split(f)[1]) if r and '｜' in r[0]]
        if de[-1] in L and sum(x[0] != de[-1][0] for x in L[max(k for k, x in enumerate(L) if x == de[-1]) + 1:]) >= 2:
            out.append((re.search(r'^id: (\S+)', head, re.M)[1], f))
    return out


def show(i, f):
    m = yaml.safe_load(open(f, encoding='utf-8').read().split('---\n', 2)[1])
    z = m.get('生卒') or {}
    g = lambda k: (z.get(k) or {}).get('公元') or '?'
    print(f"@{i} {m['姓名']} {g('生')}—{g('卒')} {str(m.get('备注') or '')[:60]}")
    n = 0
    for x in split(f)[1]:
        r = parse_line(x)
        if r:
            n += 1
            loc, t = r[0].split('｜', 1) if '｜' in r[0] else ('', r[0])
            t = t if len(t) <= 74 else t[:44] + '…' + t[-26:]
            print(f'{n}|{loc.replace("晋书·", "")}{when(r[0]) if loc else ""}|{t}')
        else:
            print(x)


def expand(plan, L):
    """小改写法 → 全文次序"""
    if not any(x[0] in '>-' for x in plan):
        return plan
    assert all(x[0] in '>-xd' for x in plan), ('小改与全文次序不可混写', plan)
    base, n = [], 0
    for x in L:
        n += bool(parse_line(x))
        base.append(str(n) if parse_line(x) else '#' + x.lstrip('# '))
    for x in plan:
        c = x[1:].split()
        if x[0] == '-':
            base.remove('#' + x[1:].strip())
            continue
        if x[0] == '>':
            ns, (w, to) = c[:-2], c[-2:]
        else:
            ns = c
        ns = [str(k) for t in ns for k in range(int(t.split('-')[0]), int(t.split('-')[-1]) + 1)]
        base = [b for b in base if b not in ns]
        if x[0] == '>':
            k = base.index(to) + (w == '后')
            base[k:k] = ns
    out = [b for k, b in enumerate(base) if b[0] != '#' or (k + 1 < len(base) and base[k + 1][0] != '#')]
    return out + [x for x in plan if x[0] in 'xd']


def decide(path):
    F, job, cur = files(), {}, None
    for ln in open(path, encoding='utf-8'):
        ln = ln.strip()
        if ln.startswith('@'):
            cur = job.setdefault(ln[1:].split()[0], [])
        elif ln:
            cur.append(ln)
    done = {}
    for i, plan in job.items():
        a, L, z = split(F[i])
        Q = [x for x in L if parse_line(x)]
        assert not [x for x in L if not parse_line(x) and not x.startswith('### ')], (i, '正文有其他内容')
        use, out, mv = [], [], []
        for ln in expand(plan, L):
            if ln[0] == '#':
                out.append('### ' + ln.lstrip('# '))
                continue
            c = ln.split()
            k = c.pop(0) if c[0] in 'xd' else ''
            ns = []
            for t in c:
                p, _, q = t.partition('-')
                ns += range(int(p), int(q or p) + 1)
            use += ns
            if k == 'x':
                mv += [Q[n - 1] for n in ns]
            elif not k:
                out += [Q[n - 1] for n in ns]
        assert sorted(use) == list(range(1, len(Q) + 1)), (i, len(Q), '缺或重', set(range(1, len(Q) + 1)) ^ set(use), [n for n in use if use.count(n) > 1])
        if mv:
            if '\n## 互见' not in z:
                z = z.rstrip('\n') + '\n\n## 互见\n\n'
            add = ''
            for x in mv:
                loc, url, kind = parse_line(x)
                if f'[{loc}]' not in z:
                    add += f'- [{loc}]({url})\n'
            h, t = z.split('\n## 互见', 1)
            m = re.search(r'\n## ', t)
            e = m.start() if m else len(t)
            z = h + '\n## 互见' + t[:e].rstrip('\n') + ('\n' if t[:e].strip() else '\n\n') + add + t[e:]
        done[F[i]] = a + '\n\n' + '\n\n'.join(out) + '\n' + z
    for f, s in done.items():
        open(f, 'w', encoding='utf-8').write(s)
    print('改', len(done), '人')


if __name__ == '__main__':
    k, rest = (sys.argv + [''])[1], sys.argv[2:]
    if k == '--筛':
        for i, f in sift():
            print(i, f)
    elif k == '--列':
        F = files()
        for i in rest:
            show(i, F[i])
    elif k == '--决定':
        decide(rest[0])
    else:
        sys.exit(__doc__)
