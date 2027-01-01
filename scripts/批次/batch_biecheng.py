"""补别称（用户 2027-01-01 准）：
  1. 字：凡本人引文中写明“某字某”而未录者，补入“字”栏（程序取出，逐一看过，误认者见 BUZI）；
  2. 诸侯王的连称（东海王越、成都王颖）：原文中确有其文者，补入“别称”；
  3. 帝号：按 docs/帝号.tsv（编号、称呼、范围）补入“别称”。
可重复运行，已有者不重加。
"""
import collections
import re
import sys
sys.path.insert(0, 'scripts')
import build_site as B

ROOT = B.ROOT
T = r'[^，。；、：？！“”‘’（）〔〕｜…\s]'
FU = set('司马 诸葛 夏侯 公孙 上官 欧阳 慕容 皇甫 长孙 宇文 令狐 东方 淳于 公羊 鲜于 闾丘 太史 申屠 公冶 乞伏 秃发 沮渠 赫连 段干 东郭 南宫 胡母 胡毋 侯史 呼延 申徒 毋丘 毌丘 夏后 乐正 王孙 漆雕 公西 主父 壶丘 北宫 左丘 钟离 叔孙 仲孙 季孙 孟孙 羊舌 梁丘 虞丘 公沙 公乘 綦毋 公祖 公良 公皙 公肩 公伯 公夏 巫马 壤驷 奚容 澹台 颛孙 宓 叔仲 罕父 步叔 左人 石作'.split())
BUZI = {'窦长君', '冯昌', '贾皇后', '赵阿', '衞文经', '韩士元'}
SHOU = {'HS010-001': '太孙', 'HS067-012': '幼孺', 'HHS014-013': '娴都'}      # 书作“字曰太孙”等，程序未取
GUO = set('齐 赵 楚 秦 燕 吴 梁 谯 鲁 中山 清河 陈留 任城 东平 彭城 元城 繁阳 乐陵 北海 东海 长沙 常山 汝南 扶风 琅邪 东莞 高密 南阳 会稽 濮阳 淮南 乐安 义阳 章武 安平 武陵 南顿 临川 '
          '城阳 新蔡 平原 乐平 南宫 西河 下邳 竟陵 新野 陇西 淮陵 汝阳 始平 高阳 太原 南平 东安 范阳 西阳 弋阳 济南 东燕 济阳 襄阳 东莱 辽东 新都 广汉 渤海 河间 成都 汝阴 真定 昌邑 新宁 中都 顺阳 乐成'.split())


def ming(n):
    n = re.sub('（.*', '', n)
    return n[2:] if n[:2] in FU and len(n) > 2 else n[1:]


def find_zi(meta, parts):
    n = re.sub('（.*', '', meta['姓名'])
    m = ming(n)
    if not m or meta.get('无名') or n in BUZI:
        return None
    hit = collections.Counter()
    for sec in ('main', '互见'):
        for q in parts.get(sec, []):
            if 'h' in q:
                continue
            t = q['text']
            for a in {n, *(x for x in meta.get('别称') or [] if len(x) > 1)}:
                a = re.escape(a)
                hit.update(re.findall(a + '(?:者)?，?字(' + T + '{1,3})(?=[，。；、（]|$)', t) * 2)
                hit.update(re.findall('(?:^|[。“｜])[^。，]{0,4}' + a + '(?:者)?，[^。字]{0,26}，字(' + T + '{1,3})(?=[，。；、]|$)', t))
            hit.update(re.findall('(?:讳|名|生|子|弟|兄|孙|女|曰)' + re.escape(m) + '，字(' + T + '{1,3})(?=[，。；、]|$)', t))
            hit.update(re.findall('(?:^|[。；，（])' + re.escape(m) + '字(' + T + '{1,3})(?=[，。；、]|$)', t))
    hit.pop('也', None)
    bz = re.match('字([^，。；、]{1,3})[，。；]', str(meta.get('备注') or ''))
    z = hit.most_common(1)[0][0] if hit else bz and bz[1]
    return None if z in (None, n) or z == m and n != '卫子夫' else z


def find_wang(pid, meta, parts):
    if meta.get('身份') != '国王' or pid[:2] == 'SJ':
        return []
    m = ming(meta['姓名'])
    if not m:
        return []
    text = '\n'.join(q['text'] for sec in ('main', '互见') for q in parts.get(sec, []) if 'h' not in q)
    out = []
    for t in re.findall('([一-鿿]{2})王' + re.escape(m), text):
        t = t if t in GUO else t[1] if t[1] in GUO else ''
        if t and t + '王' + m not in out:
            out.append(t + '王' + m)
    return out


if __name__ == '__main__':
    hao = collections.defaultdict(list)
    for x in (ROOT / 'docs' / '帝号.tsv').read_text(encoding='utf-8').splitlines()[1:]:
        c = x.split('\t')
        hao[c[0]].append(c[2])
    n = collections.Counter(); W = []
    for p in sorted((ROOT / '人物').glob('*/[!_]*.md')):
        meta, body = B.read_doc(p)
        parts = B.parse_body(body)
        i = meta['id']
        s = old = p.read_text(encoding='utf-8')
        if meta.get('字') and ',' in meta['字']:
            s = re.sub('^(字: .*)$', lambda x: x[1].replace(',', '、'), s, count=1, flags=re.M)
        z = None if meta.get('字') else SHOU.get(i) or find_zi(meta, parts)
        if z:
            n['字'] += 1
            a = '别称' if re.search('^别称:', s, re.M) else '姓名'
            s = re.sub(rf'^({a}: .*(?:\n- .*)*)$', lambda x: x[1] + f'\n字: {z}', s, count=1, flags=re.M)
        have = [str(x) for x in meta.get('别称') or []]
        w = find_wang(i, meta, parts)
        add = []
        for x in w + hao.pop(i, []):
            if x not in have + add and x != meta['姓名']:
                add.append(x)
        W += [x for x in w if x not in have]
        if add:
            n['别称'] += len(add); n['别称人'] += 1
            new = '别称: [' + ', '.join(have + add) + ']'
            s = re.sub(r'^别称:.*(?:\n- .*)*$', lambda _: new, s, count=1, flags=re.M) if re.search('^别称:', s, re.M) \
                else re.sub('^(姓名: .*)$', lambda x: x[1] + '\n' + new, s, count=1, flags=re.M)
        if s != old:
            p.write_text(s, encoding='utf-8')
    assert not hao, hao
    print(dict(n)); print(' '.join(W))
