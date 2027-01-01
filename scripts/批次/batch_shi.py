"""史子回并入史曾，史子叔并入史玄；许延年、许敞互注而不并。用户 2027-01-01 裁定。"""
import sys
sys.path.insert(0, 'scripts'); sys.path.insert(0, 'scripts/批次')
from corpus import ROOT
from mergeid import merge
from batch_zhubu import one, S, H, T

if __name__ == '__main__':
    one(H + '史曾.md', [S + '史子回.md'], '史子回, 将陵侯, 将陵哀侯', "'20'", '史子回', False,
        T % ('史子回', '史曾', '皆为宣帝祖母史良娣家人，封将陵侯') + '史记云因妻宜君杀人论弃市，以外家故不失侯。')
    one(H + '史玄.md', [S + '史子叔.md'], '史子叔, 平台侯, 平台康侯', "'20'", '史子叔', False,
        T % ('史子叔', '史玄', '皆为宣帝祖母史良娣家人，封平台侯'))
    for f, t in ((S + '许延年.md', '史记侯者年表褚先生补言许中翁（许舜）死，子延年代立为博望侯；汉书外戚恩泽侯表嗣舜者为康侯敞（许敞），时地相当而名不同，是否一人未定，两存。'),
                 (H + '许敞（博望侯）.md', '汉书外戚恩泽侯表嗣博望侯许舜者为敞；史记侯者年表褚先生补作子延年（许延年），时地相当而名不同，是否一人未定，两存。')):
        p = ROOT / f
        s = p.read_text(encoding='utf-8')
        assert '\n消歧:' not in s
        p.write_text(s.replace('\n校对状态:', f'\n消歧: {t}\n校对状态:', 1), encoding='utf-8')
    p = ROOT / S / '宜君（史子回妻）.md'
    s = p.read_text(encoding='utf-8')
    assert '\n异文:' not in s
    p.write_text(s.replace('\n校对状态:', '\n异文: 其夫史子回，汉书作史曾。\n校对状态:', 1), encoding='utf-8')
    M = {'SJ020-216': ('HS008-016', '史曾', '史记褚补作史子回'), 'SJ020-218': ('HS008-017', '史玄', '史记褚补作史子叔')}
    for name in ('扫描复核.tsv', '补正文.tsv', '品评.tsv'):
        t = ROOT / 'docs' / name
        t.write_text('\n'.join(x for x in t.read_text(encoding='utf-8').splitlines() if x.split('\t')[0] not in M) + '\n', encoding='utf-8')
    merge(M, delete=[S + '史子回.md', S + '史子叔.md'])
