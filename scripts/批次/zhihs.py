"""汉书诸志共用。旧传按文件追溯原编号，待传者按正名累积互见。"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from corpus import ROOT, juan_paras
from lizhuan import S, P, mark_built, loc_of
from stubkit import W, load_ids, built, WEIPING
from addhx import add
from bu import bu
from houhs import daibu


def part(j, pn, start, end):
    text = juan_paras("汉书", str(j))[pn-1]
    a = text.index(start)
    b = text.index(end, a) + len(end)
    return f"汉书·{j}·{pn}｜{text[a:b]}"


class Zhi:
    def __init__(self, num, title, book="汉书", pre="HS"):
        self.num = num
        self.book, self.pre = book, pre
        self.roster = f"{book}/_{title}人物表.tsv"
        self.path = ROOT / "人物" / self.roster
        self.old = {}
        self.rows = {}
        self.new = []
        self.links = []
        self.wait = []
        for f in sorted((ROOT / "人物").glob("*/_*人物表.tsv")):
            if f == self.path:
                continue
            for line in f.read_text(encoding="utf-8").splitlines()[1:]:
                r = line.split("\t")
                if len(r) == 6 and r[0].startswith(("SJ", "HS", "HHS", "SGZ")):
                    self.old.setdefault(Path(r[5]).stem if r[5] else r[1], r)

    def person(self, i, name, title, note, main, terms=None, era="西汉", role="臣属",
               hx=(), **kw):
        pid = f"{self.pre}{self.num:03d}-{i:03d}"
        if name in self.old and self.old[name][0] != pid:
            raise ValueError(name)
        self.rows[name] = [pid, name, title, note, "待立传", ""]
        meta = dict(身份=role, 备注=note, 检索词=terms or [title], **WEIPING, **kw)
        self.new.append((name, meta, main, hx, era))

    def defer(self, name, title, loc, i=None, where=None):
        row = self.old.get(name)
        if not row:
            assert i and where, name
            row = [f"{self.pre}{self.num:03d}-{i:03d}", name, title, "本传在"+where, "待立传", ""]
        self.rows[name] = [*row[:2], title, *row[3:]]
        self.wait.append((name, loc))

    def link(self, names, loc, after=None):
        for item in names.split():
            name, _, title = item.partition("=")
            row = self.old[name]
            if not row[5]:
                raise ValueError(name)
            self.rows.setdefault(name, [*row[:2], title or name.split("（")[0], "", *row[4:]])
            self.links.append((name, loc, after))

    def run(self):
        rows = list(self.rows.values())
        assert len(set(r[0] for r in rows)) == len(rows)
        data = ["编号\t正名\t本卷称谓\t备注\t状态\t文件"] + ["\t".join(r) for r in rows]
        self.path.write_text("\n".join(data)+"\n", encoding="utf-8")
        load_ids(self.roster)
        for name, meta, main, hx, era in self.new:
            W(name, meta, main=main, huxian=hx, 时代=era, first=self.book, qh=era=="上古")
        mark_built(self.roster, {k: v.replace("\\", "/") for k, v in built.items()})
        for name, loc in self.wait:
            daibu(name, [loc])
        for name, loc, after in self.links:
            path = ROOT / self.old[name][5]
            book = path.parent.name
            if after:
                bu(name, loc, after=after, book=book)
            else:
                lines = path.read_text(encoding="utf-8").splitlines()
                if not any(loc_of(l).split("｜")[0] == loc.split("｜")[0]
                           for l in lines if l.startswith(("> ", "- "))):
                    add(name, loc, book=book)
        print(self.roster, "人数", len(rows), "新立", len(self.new))
