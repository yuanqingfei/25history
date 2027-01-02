"""用户指出曹仁页混入清代曹仁虎后的复查：删“后世”“互见”里只是长名（或连读词语）一部分的误收。只跑一次。"""
import glob
import re
import sys
sys.path.insert(0, 'scripts')
sys.path.insert(0, 'scripts/批次')
from fix_chouzha import Doc, loc_of, tsv_add
from refs import resolve

# 姓名 → 长词（引文里的姓名全部落在这些长词之内才删）
LONG = {
    '曹仁': '曹仁虎 曹仁美', '秦松': '秦松龄', '庞迪': '庞迪我', '于禁': '于禁防', '子贡': '高子贡 子贡献 子贡金 子贡方物',
    '子夏': '子夏嗣', '曾参': '曾参政', '王圣': '王圣主', '马腾': '马腾风', '马援': '马援歆', '赵信': '赵信秦',
    '强国': '强国富', '石勒': '石勒水', '斛律': '斛律光', '李寿': '李寿甫', '李特': '李特立', '李雄': '李雄韬',
    '谢玄': '谢玄穹 谢玄晖 谢玄盛 谢玄风', '关平': '关平洛', '吕相': '吕相侯', '桓嗣': '桓嗣位', '王敦': '王敦煌',
    '王弥': '王弥窴', '王方': '王方壮', '张方': '张方炽', '晋宗': '晋宗英', '侯霸': '夏侯霸', '马勋': '司马勋',
    '延年': '张延年 杜延年', '申生': '王申生', '孙述': '公孙述', '陈元': '陈元龙', '句践': '鲁句践',
}

# 另删：(姓名, 定位, 说明)，均在“后世”
ROWS = [
    ('子夏', '新唐书·71下·160', '世系表中的后人'), ('子夏', '新唐书·73上·38', '世系表中的后人'),
    ('子贡', '新唐书·72上·641', '世系表中的后人'), ('子贡', '新唐书·73上·50', '世系表中的后人'),
    ('子贡', '新唐书·74下·246', '世系表中的后人'), ('子贡', '新唐书·79·52', '唐代高子贡'),
    ('子贡', '旧唐书', '唐代申子贡'), ('子贡', '新唐书', '唐代申子贡'),
    ('张苍', '新唐书·72下·534', '世系表中的后人'), ('刘庄', '新唐书·73上·277', '世系表中的辛显宗'),
    ('刘庄', '新唐书·75上·420', '世系表中的后人'), ('王莽', '清史稿·209·5', '“亲王莽古斯”连读'),
]
KEY = {'旧唐书': '申子贡', '新唐书': '申子贡'}


def rows():
    total = 0
    for name in dict.fromkeys(r[0] for r in ROWS):
        for path in glob.glob(f'人物/*/{name}.md'):
            d = Doc(path)
            if '## 后世' not in d.L:
                continue
            pid = next(l.split()[1] for l in d.L if l.startswith('id: '))
            n = 0
            for nm, ref, why in ROWS:
                if nm != name:
                    continue
                a, b = d.sec('后世')
                for i in reversed(range(a, b)):
                    loc = loc_of(d.L[i])
                    if not loc:
                        continue
                    r = loc.split('｜')[0]
                    text = resolve(loc)[0]
                    if '·' in ref:
                        hit = r == ref
                    else:
                        hit = r.split('·')[0] == ref and KEY[ref] in text
                    if not hit:
                        continue
                    del d.L[i]
                    n += 1
                    at = max(0, text.find(KEY.get(ref, '')))
                    tsv_add('回归用例.tsv', '不含', pid, f'{r}｜{text[at:at + 10] if ref in KEY else text[:40]}', why)
            if not n:
                continue
            d.drop_empty('后世')
            d.L = [re.sub(r'^(  收入后世: )(\d+)$', lambda m: m[1] + str(max(0, int(m[2]) - n)), l) for l in d.L]
            d.save()
            print(path.replace('\\', '/'), n)
            total += n
    print('另删', total, '条')


def main():
    total, files = 0, 0
    for name, longs in LONG.items():
        longs = longs.split()
        paths = glob.glob(f'人物/*/{name}.md') + glob.glob(f'人物/*/{name}（*）.md')
        assert paths, name
        for path in paths:
            d = Doc(path)
            pid = next(l.split()[1] for l in d.L if l.startswith('id: '))
            cut = {}
            for sec in ('后世', '互见'):
                if '## ' + sec not in d.L:
                    continue
                a, b = d.sec(sec)
                found = []
                for i in range(a, b):
                    loc = loc_of(d.L[i])
                    if not loc:
                        continue
                    text = resolve(loc)[0]
                    rest = text
                    for w in longs:
                        rest = rest.replace(w, '□')
                    if name in text and name not in rest:
                        w = next(w for w in longs if w in text)
                        found.append((i, loc.split('｜')[0], text, w))
                for i, ref, text, w in reversed(found):
                    del d.L[i]
                    at = text.find(w)
                    tsv_add('回归用例.tsv', '不含', pid, f'{ref}｜{text[max(0, at - 3):at + len(w) + 3]}', f'“{w}”误中')
                    if sec == '互见':
                        tsv_add('互见排除.tsv', re.sub(r'\.md$', '', path.replace('\\', '/').split('/')[-1]),
                                ref, f'“{w}”误中：{text[max(0, at - 3):at + len(w) + 3]}')
                cut[sec] = len(found)
            n = sum(cut.values())
            if not n:
                continue
            for sec in ('后世', '互见'):
                if '## ' + sec in d.L:
                    d.drop_empty(sec)
            if cut.get('后世'):
                d.L = [re.sub(r'^(  收入后世: )(\d+)$', lambda m: m[1] + str(max(0, int(m[2]) - cut['后世'])), l) for l in d.L]
            d.save()
            print(path.replace('\\', '/'), cut)
            total += n
            files += 1
    print('删', total, '条，改', files, '人')


if __name__ == '__main__':
    main()
    rows()
