"""抽查六十篇传记后的修订（2027-01-02）：只改已确定的问题，存疑者（甄季之、两刘泽、两镡显、陶洪）未动。

改完须跑 reanchor、build_yuanwen、index、verify。脚本只能跑一次（断言原状）。
"""
import re
import sys
sys.path.insert(0, 'scripts')
from bodyline import parse_line
from corpus import ROOT, juan_paras
from refs import resolve

LIST = re.compile(r'^- (?:\[(?P<loc>[^\]]+｜.+?)\]\([^)]*\)|(?P<text>.+)〔\[(?P<ref>[^\]]+)\]\([^)]*\)〕)\s*$')


def loc_of(line):
    if line.startswith('>'):
        r = parse_line(line)
        return r and r[0]
    m = LIST.match(line)
    return m and (m['loc'] or f"{m['ref']}｜{m['text']}")


class Doc:
    def __init__(self, f):
        self.p = ROOT / f
        self.L = self.p.read_text(encoding='utf-8').split('\n')

    def save(self):
        s = re.sub(r'\n{3,}', '\n\n', '\n'.join(self.L))
        self.p.write_text(s.rstrip('\n') + '\n', encoding='utf-8')

    def sec(self, name):
        """节的行号范围：'传'＝第一个二级标题之前的引文。"""
        h = [i for i, l in enumerate(self.L) if l.startswith('## ')]
        if name == '传':
            return 0, h[0] if h and not self.L[h[0]].startswith('## 世系') else len(self.L)
        a = self.L.index('## ' + name)
        return a, next((i for i in h if i > a), len(self.L))

    def find(self, ref, has='', sec='传'):
        a, b = self.sec(sec)
        hit = []
        for i in range(a, b):
            loc = loc_of(self.L[i])
            if loc and loc.split('｜')[0] == ref and has in resolve(loc)[0]:
                hit.append(i)
        assert len(hit) == 1, (self.p.name, sec, ref, has, len(hit))
        return hit[0]

    def take(self, ref, has='', sec='传'):
        return self.L.pop(self.find(ref, has, sec))

    def put(self, i, *items):
        """在第 i 行之前插入引文或小标题。"""
        out = []
        for x in items:
            out += [x if x.startswith('#') else '> ' + x, '']
        self.L[i:i] = out

    def after(self, ref, *items, has='', sec='传'):
        self.put(self.find(ref, has, sec) + 2, *items)

    def before(self, ref, *items, has=''):
        self.put(self.find(ref, has), *items)

    def end(self, *items):
        a, b = self.sec('传')
        self.put(b, *items)

    def field(self, key, value):
        """改或增 YAML 单行字段；value 为 None 则删。"""
        end = self.L.index('---', 1)
        i = next((n for n in range(1, end) if self.L[n].startswith(key + ':')), None)
        if i is None:
            self.L.insert(end, f'{key}: {value}')
        else:
            self.L[i] = f'{key}: {value}'

    def evidence(self, *items):
        a, b = self.sec('品评依据')
        self.L[a + 1:b] = [''] + ['- ' + x for x in items] + ['']

    def huxian(self, item):
        a, b = self.sec('互见')
        while not self.L[b - 1].strip():
            b -= 1
        self.L.insert(b, '- ' + item)

    def drop_empty(self, name):
        a, b = self.sec(name)
        if not any(x.strip() for x in self.L[a + 1:b]):
            del self.L[a:b]


def q(ref, start=None, end=None):
    """定位符：整段，或从 start 起至 end 止。"""
    b, j, pn = ref.split('·')
    lo, _, hi = pn.partition('-')
    p = ''.join(juan_paras(b, j)[int(lo) - 1:int(hi or lo)])
    i = p.index(start) if start else 0
    k = p.index(end, i) + len(end) if end else len(p)
    return f'{ref}｜{p[i:k]}'


def tsv_add(name, *cols):
    with open(ROOT / 'docs' / name, 'a', encoding='utf-8', newline='\n') as f:
        f.write('\t'.join(cols) + '\n')


def pingping(pid, level, typ, reason, refs):
    """docs/品评.tsv 同步。"""
    p = ROOT / 'docs' / '品评.tsv'
    s = p.read_bytes().decode('utf-8')
    L = s.split('\n')
    n = 0
    for i, l in enumerate(L):
        c = l.rstrip('\r').split('\t')
        if c[0] == pid:
            c[2], c[3], c[5], c[6] = level, typ, reason, ' ‖ '.join(refs)
            L[i] = '\t'.join(c) + ('\r' if l.endswith('\r') else '')
            n += 1
    assert n >= 1, pid
    p.write_bytes('\n'.join(L).encode('utf-8'))


def main():
    # 1 李桓（吴）：删清代同名作者书目，按两卷记年分列
    d = Doc('人物/三国志/李桓.md')
    for r in ('清史稿·146·22', '清史稿·148·12'):
        d.take(r, sec='后世')
        tsv_add('互见排除.tsv', '李桓', r, '清代撰书的李桓，非吴庐陵贼')
        tsv_add('回归用例.tsv', '不含', 'SGZ047-035', f'{r}｜李桓撰', '清代同名作者')
    d.drop_empty('后世')
    five = d.take('三国志·47·36')
    d.before('三国志·47·34', '### 为乱')
    d.after('三国志·60·24', q('三国志·60·24', '权复诏岱', '传首诣都。'), q('三国志·60·24', '厉负险作乱', '已降复叛。'),
            '### 吴主传所记')
    d.end(five[2:])
    d.field('备注', '庐陵贼；吴主传记五年为吾粲所获，吕岱传记四年岱分部讨击、桓厉等皆见斩获传首，两卷记年与结局措辞不同')
    t = '\n'.join(d.L).replace("  清史稿: ['146', '148']\n", '').replace('  收入后世: 2\n', '  收入后世: 0\n')
    d.L = t.split('\n')
    d.save()

    # 2 慕容全：设谋者是王猛
    d = Doc('人物/晋书/慕容全.md')
    d.field('品评', '普通')
    d.field('推断理由', '受王猛伪传父命所诱而奔燕')
    d.field('备注', '垂世子，与垂奔苻坚；王猛引为参军，令人诡传垂语，全信之，奔还慕容𬀩；盛即位追尊献庄皇帝')
    ev = q('晋书·123·4', '猛乃令人诡传', '乃奔𬀩。')
    d.evidence(ev)
    for r in ('晋书·124·12', '晋书·124·14'):
        d.take(r, sec='互见')
    d.drop_empty('互见')
    d.save()
    pingping('JS123-002', '普通', '行事推断', '受王猛伪传父命所诱而奔燕', [ev])

    # 3 陈良
    d = Doc('人物/汉书/陈良.md')
    ev = [q('汉书·94下·65', '即谋劫略', '共杀戊己校尉刀护'), q('汉书·94下·65', '良等尽胁略', '入匈奴。')]
    d.evidence(*ev)
    t = '\n'.join(d.L).replace('  卒: null\n', '  卒:\n    公元: 14年\n    原文纪年: 天凤元年\n    推算: 王莽天凤元年为14年\n    依据:\n    - '
                               + q('汉书·94下·73', '莽作焚如之刑', '烧杀陈良等') + '\n', 1)
    d.L = t.split('\n')
    d.save()
    pingping('HS094-163', '小人', '行事推断', '杀校尉，降匈奴', ev)

    # 4 曹伟能：补跳段
    d = Doc('人物/汉书/曹伟能.md')
    d.after('汉书·97下·83', q('汉书·97下·84'))
    d.after('汉书·97下·85', *[q(f'汉书·97下·{n}') for n in range(86, 93)])
    i = d.find('汉书·97下·96')
    d.L[i] = '> ' + q('汉书·97下·96', '饮药死。', '饮药死。')
    d.save()

    # 5 班超：班昭上书；品评改据赞
    d = Doc('人物/后汉书/班超.md')
    d.after('后汉书·47·19', *[q(f'后汉书·47·{r}') for r in ('20-22', '23-25', '26-28', '29-31', '32-33')])
    ev = q('后汉书·47·54', '定远慷慨', '专功西遐。')
    d.evidence(ev)
    d.field('品评依据类型', '史臣论赞')
    d.L = [l for l in d.L if not l.startswith('推断理由:')]
    d.save()
    pingping('HHS047-001', '君子', '史臣论赞', '', [ev])

    # 6 王导　7 桓温：补跳段
    d = Doc('人物/晋书/王导.md')
    d.after('晋书·65·7', *[q(f'晋书·65·{r}') for r in ('8-10', '11-13', '14-16', '17-18')])
    d.save()
    d = Doc('人物/晋书/桓温.md')
    d.after('晋书·98·115', *[q(f'晋书·98·{r}') for r in ('116-118', '119-121', '122-124', '125-126')])
    d.after('晋书·98·131', *[q(f'晋书·98·{r}') for r in ('132-134', '135-137', '138-140', '141-143', '144-146', '147-149')])
    d.after('晋书·98·151', *[q(f'晋书·98·{r}') for r in ('152-154', '155-157', '158')])
    d.save()

    # 8 郭攸之
    d = Doc('人物/三国志/郭攸之.md')
    d.after('三国志·35·12', q('三国志·35·13'), q('三国志·35·14', '然后施行', '有所广益。'))
    d.end(q('三国志·39·12', '攸之性素和顺', '允皆专之矣。'))
    d.save()

    # 9 召平（齐相）：补本纪异说
    d = Doc('人物/史记/召平（齐相）.md')
    r = q('史记·9·23', '相召平迺反', '王因杀其相')
    d.huxian(r)
    d.field('异文', '史记齐悼惠王世家记召平自杀，吕太后本纪记齐王“因杀其相”')
    d.save()
    tsv_add('回归用例.tsv', '含', 'SJ009-038', r, '死法异说')

    # 10 刘泽（燕敬王）：昭帝时诏狱与之无涉
    d = Doc('人物/史记/刘泽.md')
    d.take('汉书·36·13', sec='互见')
    d.field('异文', '荆燕世家记泽与齐王合谋西行；齐悼惠王世家记泽受祝午之诈、兵为齐所并，借口入关议立而行')
    d.save()
    tsv_add('互见排除.tsv', '刘泽', '汉书·36·13', '昭帝时谋反案中的刘泽，燕敬王已先卒')
    tsv_add('回归用例.tsv', '不含', 'SJ009-030', '汉书·36·13｜杂治刘泽诏狱', '昭帝时另一刘泽')

    # 11 曹窋：补早年与承爵、结局
    d = Doc('人物/史记/曹窋.md')
    d.take('史记·54·16', sec='互见')
    d.take('史记·54·18', sec='互见')
    d.before('史记·96·11', '### 早年与嗣侯', q('史记·54·16', '参子窋为中大夫', '天下事非若所当言也。”'), q('史记·54·17', '子窋代侯。', '子窋代侯。'),
             '### 高后时')
    d.end('### 结局', q('史记·54·18', '平阳侯窋，高后时', '谥为静侯。'))
    d.save()

    # 12 王甫：补结局；王吉入族
    d = Doc('人物/后汉书/王甫.md')
    d.end(q('后汉书·77·32', '球自临考甫等', '五毒备极。'), q('后汉书·77·32', '箠朴交至', '父子悉死杖下。'),
          q('后汉书·77·32', '乃僵磔甫尸于夏城门', '“贼臣王甫”。'))
    d.save()
    d = Doc('家族/王（中常侍·王甫）.md')
    end = d.L.index('---', 1)
    d.L[end:end] = ['- id: HHS037-013', '  姓名: 王吉（国相）', '  世代: 2', '  关系: 王甫养子，沛相，以酷暴闻，死于洛阳狱',
                    '  依据: 后汉书·77·36｜中常侍甫之养子也', '  父: HHS078-059']
    d.save()
    d = Doc('人物/后汉书/王萌（永乐少府）.md')
    d.field('异文', '官名，后汉书卷77作永乐少府，卷78作长乐少府')
    d.save()

    # 13 王恂
    d = Doc('人物/三国志/王恂（王肃子）.md')
    d.take('晋书·40·15', sec='后世')
    d.drop_empty('后世')
    d.field('时代', '三国魏陈留王至西晋武帝时')
    d.L = '\n'.join(d.L).replace('  收入后世: 1\n', '  收入后世: 0\n').split('\n')
    d.save()

    # 14 朱勃：少年事提前
    d = Doc('人物/后汉书/朱勃.md')
    d.take('后汉书·24·50')
    d.before('后汉书·24·29', '### 少年', q('后汉书·24·50', '勃字叔阳', '不过县令。'), '### 为马援讼冤')
    d.end(q('后汉书·24·50', '援后虽贵', '子谷二千斛。'))
    d.save()

    # 15 周举：世系与传末评语
    d = Doc('家族/周（汝南汝阳·周防）.md')
    d.L = '\n'.join(d.L).replace('后汉书·61·61｜时权富子弟多以人事得举', q('后汉书·61·38', '周举字宣光', '防之子')).split('\n')
    d.save()
    d = Doc('人物/后汉书/周举.md')
    i = d.find('后汉书·61·66')
    d.L[i] = '> ' + q('后汉书·61·65', '若李固、周举', '政事贞固')
    d.save()

    # 16 王武（柘公）
    d = Doc('人物/史记/王武（柘公）.md')
    d.L = [l for l in d.L if not l.startswith(('- [史记·95·25｜击破柘公王武', '- [史记·98·7｜汉军败还'))]
    d.before('史记·54·5', q('史记·95·25', '项羽击，大破汉王', '从击破之。'), q('史记·98·7', '汉军败还', '王武等。'))
    d.end(q('史记·95·25', '击破柘公王武', '燕西'))
    d.field('时代', '秦末楚汉之际')
    d.field('异文', '外黄之战与燕西之战是否一事未详')
    d.save()

    # 19 黄极中：两表不合，卒年存疑
    d = Doc('人物/史记/黄极中.md')
    t = '\n'.join(d.L).replace('公元: 前169年', '公元: 前169年？').replace('异文: 汉书功臣表作“邔严矦黄极忠”', '异文: 汉书功臣表作“邔严矦黄极忠”，记“二十七年薨”，与史记孝文十二年嗣侯元年的年数不合')
    d.L = t.split('\n')
    d.save()

    # 20 霍光：品评改据班固赞
    d = Doc('人物/汉书/霍光.md')
    ev = [q('汉书·68·73', '受襁褓之托', '虽周公、阿衡，何以加此！'), q('汉书·68·73', '然光不学亡术', '哀哉！')]
    d.evidence(*ev)
    d.field('品评依据类型', '史臣论赞')
    d.L = [l for l in d.L if not l.startswith('推断理由:')]
    d.save()
    pingping('SJ013-003', '君子', '史臣论赞', '', ev)

    # 21 尹奉：同役两载，本传取卷25
    d = Doc('人物/三国志/尹奉.md')
    nine = d.take('三国志·9·7')
    d.take('三国志·16·104', sec='互见')
    d.huxian(loc_of(nine))
    d.field('异文', '讨马超之年，三国志卷25作十七年九月，卷9作十九年')
    d.save()

    # 22 班固：分节
    d = Doc('人物/后汉书/班固.md')
    for r, h in (('后汉书·40上·38', '少年与荐士'), ('后汉书·40上·59', '修史'), ('后汉书·40上·61', '两都赋'),
                 ('后汉书·40下·57', '论匈奴和亲'), ('后汉书·40下·59', '典引'), ('后汉书·40下·95', '从窦宪与下狱')):
        d.before(r, '### ' + h)
    d.save()


if __name__ == '__main__':
    main()
