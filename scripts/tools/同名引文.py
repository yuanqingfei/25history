"""查同名异传在正文、后世、互见中重复引用的文字。输出候选供逐条核实，不自动删改。"""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bodyline import all_files, parse_line
from reanchor import split_huxian
from refs import resolve


def candidates():
    groups = defaultdict(list)
    for f in all_files():
        if "人物" in f.parts:
            groups[f.stem.split("（", 1)[0]].append(f)
    for name, files in sorted(groups.items()):
        if len(files) < 2:
            continue
        quotes = defaultdict(set)
        for f in files:
            body = f.read_text(encoding="utf-8").split("---\n", 2)[2]
            body, links = split_huxian(body)
            for line in body.splitlines():
                ref = parse_line(line)
                if ref:
                    links.append(ref[0])
            for loc in links:
                text, meta = resolve(loc)
                if name in text:
                    key = (meta["name"], meta["juan"], meta["para"], text)
                    quotes[key].add(f"{f.parent.name}/{f.stem}")
        for (book, juan, para, text), people in quotes.items():
            if len(people) > 1:
                p = "-".join(map(str, para)) if isinstance(para, tuple) else str(para)
                yield name, f"{book}·{juan}·{p}", "、".join(sorted(people)), text


if __name__ == "__main__":
    print("同名\t位置\t人物\t引文")
    for row in candidates():
        print(*row, sep="\t")
