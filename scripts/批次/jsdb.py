"""晋书：登记待补互见（本传在他卷、尚未立传者）。daibu("59", "姓名|定位简式")；已立传者改写互见。"""
import re
import jsfast
from jskit import spec, ROOT, find_book
from addhx import add


def daibu(J, txt):
    p = ROOT / "docs/待补互见.tsv"; L = p.read_text(encoding="utf-8").splitlines(); have = set(L)
    for ln in txt.strip().splitlines():
        nm, sp = ln.split("|", 1)
        ls = spec(sp, J, [re.sub(r"（.*", "", nm)])
        if find_book(nm):
            add(nm, *ls, book=find_book(nm)); continue
        for l in ls:
            if f"{nm}\t{l}" not in have:
                L.append(f"{nm}\t{l}"); have.add(f"{nm}\t{l}")
    p.write_text("\n".join(L) + "\n", encoding="utf-8")


# 自动互见中屡次误中之同名异人（晋书卷59起）
SK = ("位居（夫余大使）", "吴皇后（刘备）", "太康", "孟观（永宁衞尉）", "张华（张恭从弟）", "张方（张燕子）", "文武（文休子）", "王乔（王基从弟）", "王起（散将）", "贾模（贾穆子）", "张辅", "傅祗（魏博士）", "刘曜（军营令史）", "司马氏（荀霬妻）", "孙耽", "王业（散骑常侍）", "王廙（王基孙）", "王族", "田氏（宣阳乡君）", "相土", "刘准（司马亮长史）", "王含（蜀监军）", "陈本", "于武（坞主）", "李龙（司马亮帐下督）", "孙恩（孙𬘭弟）", "孙泰", "徐邈", "王冲（广汉）", "王才（骑都尉）", "王景（左衞将军）", "王氏（卞隆妻）", "王皇后（齐王芳）", "何曾", "少康", "文恭", "曹氏（夏侯尚妻）", "桓彝（吴）", "吴平", "孙安（孙贲子）", "赵广", "王颖（王导弟）", "陈规", "王基", "王象", "马齐", "高尚（抚夷将军）", "王矩（长沙国左常侍）", "顾彦", "王平（蜀）", "刁玄", "士匡", "孙封", "温生（温恢子）", "晋兴", "陈时", "周玘（广德人）", "孟康", "谢浮", "孙绰", "马勋")
