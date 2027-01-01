"""史记卷20褚先生所补侯表与汉书同人异名者七组并入汉书条。用户 2026-12-31 裁定。"""
import re
import sys
sys.path.insert(0, 'scripts'); sys.path.insert(0, 'scripts/批次')
from corpus import ROOT
from mergeid import merge


def q(f):
    """取旧文件正文各条（不含互见、品评依据）"""
    s = (ROOT / f).read_text(encoding='utf-8').split('自动生成：结束 -->')[1].split('\n## ')[0]
    return [x for x in s.split('\n') if x.startswith('> ')]


def one(new, olds, alias, vol, kw, first, note, origin=None, hx=False, heads=()):
    """olds 正文并入 new：first 为真置于本书引文之前；hx 为真入互见"""
    p = ROOT / new
    s = p.read_text(encoding='utf-8')
    pre, rest = s.split('自动生成：结束 -->')
    L = [x for o in olds for x in q(o)]
    main, sep, tail = rest.partition('\n## ')
    if hx:
        L = [re.sub(r'^> (.*)〔\[(.*?)\]\((.*?)\)〕$', r'- [\2｜\1](\3)', x) for x in L]
        assert tail.startswith('互见\n\n')
        tail = '互见\n\n' + '\n'.join(L) + '\n' + tail[len('互见\n\n'):]
    else:
        old = [x for x in main.split('\n') if x.strip()]
        main = '\n\n' + '\n\n'.join(L + old if first else old + L) + '\n'
    if re.search(r'^别称: \[', pre, re.M):
        pre = re.sub(r'^别称: \[', f'别称: [{alias}, ', pre, count=1, flags=re.M)
    else:
        pre = re.sub(r'^(姓名: .*)$', rf'\1\n别称: [{alias}]', pre, count=1, flags=re.M)
    if origin and not re.search(r'^籍贯:', pre, re.M):
        pre = pre.replace('\n时代:', f'\n籍贯: {origin}\n时代:', 1)
    pre = pre.replace('出现卷:\n', f'出现卷:\n  史记: [{vol}]\n', 1).replace('已查: [汉书', '已查: [史记, 汉书', 1)
    pre = re.sub(r'^检索词: \[(.*)\]$', rf'检索词: [\1, {kw}]', pre, count=1, flags=re.M)
    assert '\n异文:' not in pre
    pre = pre.replace('\n校对状态:', f'\n异文: {note}\n校对状态:', 1)
    p.write_text(pre + '自动生成：结束 -->' + main + sep + tail, encoding='utf-8')


S, H = '人物/史记/', '人物/汉书/'
T = '史记侯者年表褚先生补作“%s”，汉书作“%s”；%s，为一人。'
if __name__ == '__main__':
    one(H + '王山寿（商利侯）.md', [S + '王山（商利侯）.md'], '王山', "'20'", '商利侯王山', True,
        T % ('王山', '王山寿', '封号与诱捕上官安之功相同') + '免侯之由，史记云为代太守被告、系狱会赦，汉书云坐故劾十人罪不直。', '齐')
    one(H + '赵长平（爰戚侯）.md', [H + '赵长年.md', S + '赵成（爰戚侯）.md'], '赵长年, 赵成', "'20'", '爰戚侯赵成', True,
        '汉书功臣表作“赵长平”，楚元王传作“长年”，史记侯者年表褚先生补作“赵成”；皆以告楚王延寿反闻，表中封爰戚侯，为一人。史记“后复坐祝诅灭国，自杀”承上“广陵不变更”，当指广陵王。')
    one(H + '王无故（平昌侯）.md', [S + '王长君.md'], '王长君', "'20'", '王长君', True,
        T % ('王长君', '王无故', '皆为宣帝舅，封平昌侯'), '赵国常山广望')
    one(H + '王武（乐昌侯）.md', [S + '王稚君（乐昌侯）.md'], '王稚君', "'20'", '王稚君', True,
        T % ('王稚君', '王武', '皆为宣帝舅、平昌侯之弟，封乐昌侯'), '赵国常山广望')
    one(H + '史高.md', [S + '史子长.md'], '史子长', "'20', '22'", '史子长', False,
        T % ('史子长', '史高', '皆以宣帝外家发觉霍氏谋反封乐陵侯，为大司马车骑将军'), hx=True)
    one(H + '许舜.md', [S + '许中翁.md'], '许中翁, 博望侯, 博望顷侯', "'20'", '许中翁', False,
        T % ('许中翁', '许舜', '皆为许广汉弟、长乐衞尉，封博望侯') + '嗣子，史记作延年，汉书表作敞。')
    one(H + '许延寿.md', [S + '许翁孙.md'], '许翁孙', "'20'", '许翁孙', False,
        T % ('许翁孙', '许延寿', '皆为许广汉弟，以强弩将军击西羌，为大司马，子汤嗣') + '封号，史记作乐平，汉书作乐成。')
    # 史高品评：史记褚先生补有“重厚忠信”之评，随之移入
    p = ROOT / H / '史高.md'
    s = p.read_text(encoding='utf-8')
    a = '品评: 普通\n品评依据类型: 无\n'
    assert a in s
    ping = (ROOT / S / '史子长.md').read_text(encoding='utf-8').split('\n## 品评依据\n')[1].strip()
    s = s.replace(a, '品评: 君子\n品评依据类型: 史家叙评\n').replace('\n## 互见\n', f'\n## 品评依据\n\n{ping}\n\n## 互见\n', 1)
    p.write_text(s, encoding='utf-8')
    M = {'SJ020-206': ('HS017-058', '王山寿（商利侯）', '史记褚补作王山'), 'SJ020-222': ('HS017-069', '赵长平（爰戚侯）', '史记褚补作赵成'),
         'HS036-007': ('HS017-069', '赵长平（爰戚侯）', '楚元王传作长年'), 'SJ020-224': ('HS018-036', '王无故（平昌侯）', '史记褚补作王长君'),
         'SJ020-225': ('HS018-039', '王武（乐昌侯）', '史记褚补作王稚君'), 'SJ020-219': ('HS018-045', '史高', '史记褚补作史子长'),
         'SJ020-212': ('HS008-018', '许舜', '史记褚补作许中翁'), 'SJ020-214': ('HS008-036', '许延寿', '史记褚补作许翁孙')}
    # 并入他人者，扫描复核、补正文、品评各表的旧编号一并处理
    for name in ('扫描复核.tsv', '补正文.tsv', '品评.tsv'):
        t = ROOT / 'docs' / name
        L = [x for x in t.read_text(encoding='utf-8').splitlines() if x.split('\t')[0] not in M]
        if name == '品评.tsv':
            L = ['HS018-045\t史高\t君子\t史家叙评\t\t\t史记·20·123｜以宣帝大母家贵，侍中，重厚忠信。' if x.startswith('HS018-045\t') else x for x in L]
        t.write_text('\n'.join(L) + '\n', encoding='utf-8')
    merge(M, delete=[S + n for n in ('王山（商利侯）.md', '赵成（爰戚侯）.md', '王长君.md', '王稚君（乐昌侯）.md', '史子长.md', '许中翁.md', '许翁孙.md')] + [H + '赵长年.md'])
