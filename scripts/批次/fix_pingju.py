"""品评依据只引了“字某，某地人”的四人，改引史臣论赞原句；等第不变。只跑一次。"""
import sys
sys.path.insert(0, 'scripts')
sys.path.insert(0, 'scripts/批次')
from corpus import juan_paras
from fix_chouzha import Doc, pingping, q

for f, pid, ref, a, b in (
        ('后汉书/刘虞', 'HHS073-001', '后汉书·73·24', '刘虞守道慕名', '季汉之名宗子也！'),
        ('后汉书/郭太（林宗）', 'HHS068-001', '后汉书·68·32', '林宗怀宝', '永言时道。'),
        ('后汉书/陈蕃', 'HHS066-001', '后汉书·66·39', '陈蕃芜室', '志清天纲。'),
        ('汉书/胡建', 'HS067-004', f"汉书·67·{len(juan_paras('汉书', '67'))}", '胡建临敌敢断', '军旅不队。')):
    d = Doc(f'人物/{f}.md')
    ev = q(ref, a, b)
    d.evidence(ev)
    d.field('品评依据类型', '史臣论赞')
    d.L = [x for x in d.L if not x.startswith('推断理由:')]
    d.save()
    pingping(pid, '君子', '史臣论赞', '', [ev])
