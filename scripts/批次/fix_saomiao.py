"""全库筛查后的修订（2027-01-02）：正文半句补全、跳段补齐、句末混入的下一传姓名删去、跨节重复的互见删去。

用法：fix_saomiao.py 扫描结果.json（含 cls 分类）。只改已核定的类别；只对 5778181d7 之后的原状跑一次。
表格单元、他人文章引子（“……曰：”而全文非本人所作）保留原状。
"""
import json
import re
import sys
sys.path.insert(0, 'scripts')
from bodyline import parse_line
from corpus import ROOT, juan_paras
from refs import resolve

# 只补完当前这一句，不补中间整段（传主只是在他人文章、名单、医案、证词里被提到）
ONLY_SENTENCE = set(
    '隗义 周宗 杨广（天水） 王遵（霸陵） 宫崇 军（史玉母） 史玉 尹初 尹次 宋光 檀石槐 豫且 燕将（守聊城） '
    '刘明（前燕） 王宪（前燕） 张靖（博士） 刁攸 向雄 庞札 周谟 荣邵期 臣续澹 司马焕 殷祐 '
    '王舜（中黄门） 靳严 于客子 张弃 曹晓 王偏 臧兼 许美人 遵（掖庭）'.split())
ONLY_AT = {('刘波', 30), ('许美人', 80), ('王偏', 100), ('臧兼', 100), ('于客子', 100), ('许美人', 100)}
# 本人（或写本人）的长文：引子后整篇缺失，补到引号收束的段
SPEECH = {('李夫人', 37): 51, ('秦二世', 72): 73, ('班婕妤', 61): 79, ('许皇后（成帝）', 5): 8, ('张载', 293): 301}
TRIM_SHORT = set(range(47, 57)) | {103, 104, 109, 116}
SPEECH_SHORT = {6, 31, 33, 37, 38, 75}
TERM = '。！？!?'
CLOSE = '”’』」）》】'


def cut_end(s):
    """句末位置（含后引号）；没有句末标点返回 None。"""
    m = next((i for i, c in enumerate(s) if c in TERM), None)
    if m is None:
        return None
    m += 1
    while m < len(s) and s[m] in CLOSE:
        m += 1
    return m


def head_of(s):
    m = max(s.rfind(c) for c in TERM) + 1
    while m < len(s) and s[m] in CLOSE:
        m += 1
    return s[:m]


def info(line):
    r = line.startswith('> ') and parse_line(line)
    if not r:
        return None
    t, meta = resolve(r[0])
    pn = meta['para']
    lo, hi = pn if isinstance(pn, tuple) else (pn, pn)
    return meta['book'], str(meta['juan']), lo, hi, t


class Doc:
    def __init__(self, f):
        self.p = ROOT / f
        self.L = self.p.read_text(encoding='utf-8').split('\n')
        self.name = self.p.stem

    def body(self):
        end = next((i for i, l in enumerate(self.L) if l.startswith('## ')), len(self.L))
        return [(i, x) for i in range(end) if (x := info(self.L[i]))]

    def locate(self, x):
        hit = [(i, q) for i, q in self.body()
               if q[:2] == (x['b'], x['j']) and q[3] == x['hi'] and q[4].rstrip().endswith(x['tail'].rstrip())]
        assert hit, (self.name, x)
        return hit[0]

    def covered(self, b, j):
        return {k for _, q in self.body() if q[:2] == (b, j) for k in range(q[2], q[3] + 1)}

    def save(self):
        self.p.write_text('\n'.join(self.L), encoding='utf-8')


def chunks(b, j, nums):
    """连续段号按每 3 段一组写成整段引文。"""
    P = juan_paras(b, j)
    out, run = [], []
    for n in nums + [None]:
        if run and (n is None or n != run[-1] + 1 or len(run) == 3):
            lo, hi = run[0], run[-1]
            r = f'{lo}-{hi}' if hi > lo else str(lo)
            out += [f"> {b}·{j}·{r}｜{''.join(P[lo - 1:hi])}", '']
            run = []
        if n is not None:
            run.append(n)
    return out


def complete(d, x):
    """把停在半句的引文续到句末。返回是否改动。"""
    i, (b, j, lo, hi, t) = d.locate(x)
    P = juan_paras(b, j)
    have = d.covered(b, j)
    parts, k, done = [], hi, False
    while not done and k < len(P) and k + 1 not in have and k - hi < 12:
        s = P[k]
        k += 1
        e = cut_end(s)
        parts.append((k, s if e is None else s[:e]))
        done = e is not None
    if not parts:
        return False
    # 续文并入本条（跨度不超过 3 段），超出部分另起
    join = [p for p in parts if p[0] - lo <= 2]
    rest = parts[len(join):]
    new = []
    if join:
        end = join[-1][0]
        r = f'{lo}-{end}' if end > lo else str(lo)
        new.append(f"> {b}·{j}·{r}｜{t}{''.join(s for _, s in join)}")
        d.L[i:i + 1] = new
    else:
        new.append(d.L[i])
    at = i + 1
    for n in range(0, len(rest), 3):
        g = rest[n:n + 3]
        r = f'{g[0][0]}-{g[-1][0]}' if len(g) > 1 else str(g[0][0])
        add = ['', f"> {b}·{j}·{r}｜{''.join(s for _, s in g)}"]
        d.L[at:at] = add
        at += 2
    return True


def fill(d, x, upto):
    """在半句引文之后补入 hi+1..upto 各段（已引者除外）。"""
    i, (b, j, lo, hi, t) = d.locate(x)
    have = d.covered(b, j)
    nums = [n for n in range(hi + 1, upto + 1) if n not in have]
    if not nums:
        return False
    d.L[i + 1:i + 1] = [''] + chunks(b, j, nums)[:-1]
    return True


def trim(d, x):
    i, (b, j, lo, hi, t) = d.locate(x)
    frag = x['frag']
    assert t.rstrip().endswith(frag), (d.name, t[-20:], frag)
    new = head_of(t.rstrip())
    assert new and len(t.rstrip()) - len(new) <= len(frag) + 2, (d.name, t[-30:], frag)
    r = f'{lo}-{hi}' if hi > lo else str(lo)
    d.L[i] = f'> {b}·{j}·{r}｜{new}'


def main(path):
    cls = json.load(open(path, encoding='utf-8'))
    jobs = [('trim', x) for x in cls['heading']]
    for n, x in enumerate(cls['shortfrag']):
        if n in TRIM_SHORT:
            jobs.append(('trim', x))
        elif n not in SPEECH_SHORT:
            jobs.append(('mend', x))
    jobs += [('mend', x) for x in cls['mid']]
    jobs += [('speech', x) for x in cls['speech']]
    # 张载的“故尝试论之：”在短尾类里
    jobs += [('speech', x) for x in [cls['shortfrag'][75]]]
    count = dict(trim=0, fill=0, sentence=0, speech=0, skip=0)
    docs = {}
    # 同一文件内从后往前改，行号与邻接判断不受影响
    for kind, x in sorted(jobs, key=lambda k: (k[1]['f'], -k[1]['hi'])):
        d = docs.setdefault(x['f'], Doc(x['f']))
        if kind == 'trim':
            trim(d, x)
            count['trim'] += 1
        elif kind == 'speech':
            end = SPEECH.get((d.name, x['hi']))
            if end and fill(d, x, end):
                count['speech'] += 1
                complete(d, dict(b=x['b'], j=x['j'], hi=end, tail=''))
        else:
            dist = x['dist']
            whole = (dist and 2 <= dist <= 25 and d.name not in ONLY_SENTENCE
                     and (d.name, x['hi']) not in ONLY_AT)
            if whole and fill(d, x, x['hi'] + dist - 1):
                count['fill'] += 1
            elif complete(d, x):
                count['sentence'] += 1
            else:
                count['skip'] += 1
    for d in docs.values():
        d.save()
    print(len(docs), '个文件', count)


def dedupe(path):
    """删去与正文或后世完全重复（或被其包含）的互见行。"""
    dups = json.load(open(path, encoding='utf-8'))['dups']
    by = {}
    for x in dups:
        by.setdefault(x['f'], set()).add(x['line'])
    n = 0
    for f, lines in by.items():
        p = ROOT / f
        head, sep, tail = p.read_text(encoding='utf-8').partition('\n## 互见\n')
        assert sep, f
        nxt = tail.find('\n## ')
        sec, after = (tail, '') if nxt < 0 else (tail[:nxt], tail[nxt:])
        keep = [l for l in sec.split('\n') if l not in lines]
        n += len(sec.split('\n')) - len(keep)
        if any(l.strip() for l in keep):
            s = head + sep + '\n'.join(keep) + after
        else:
            s = head.rstrip('\n') + '\n' + after
        p.write_text(s, encoding='utf-8')
    print('删互见', n, '条，', len(by), '个文件')


if __name__ == '__main__':
    {'补': main, '去重': dedupe}[sys.argv[1]](sys.argv[2])
