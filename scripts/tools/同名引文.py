"""查同名异传的正文、后世、互见。默认找相同引文，--overlap 找摘录不同但人名位置相同的引文对。"""
import argparse
import re
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bodyline import all_files, parse_line, span
from reanchor import split_huxian
from refs import resolve


def candidates(overlap=False):
    groups = defaultdict(list)
    for f in all_files():
        if "人物" in f.parts:
            groups[f.stem.split("（", 1)[0]].append(f)
    for name, files in sorted(groups.items()):
        if len(files) < 2 or (overlap and len(name) < 2):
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
                if name not in text:
                    continue
                person = f"{f.parent.name}/{f.stem}"
                if overlap:
                    # 以整卷中的人名起点比较，避免把同段不同位置的同名者混在一起。
                    volume, (start, _) = span(loc)
                    for hit in re.finditer(re.escape(name), text):
                        quotes[volume, start + hit.start()].add((person, loc.split("｜")[0], text))
                else:
                    key = (meta["name"], meta["juan"], meta["para"], text)
                    quotes[key].add(person)
        if overlap:
            # 同一对引文可能重叠多次，只列一次。
            pairs = {(a, b) for entries in quotes.values()
                     for a, b in combinations(sorted(entries), 2)
                     if a[0] != b[0] and a[2] != b[2]}
            for (a, ka, ta), (b, kb, tb) in sorted(pairs):
                yield name, a, ka, b, kb, ta, tb
            continue
        for (book, juan, para, text), people in quotes.items():
            if len(people) > 1:
                p = "-".join(map(str, para)) if isinstance(para, tuple) else str(para)
                yield name, f"{book}·{juan}·{p}", "、".join(sorted(people)), text


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--overlap", action="store_true", help="查两字及以上同名者引用范围不同的重叠引文")
    args = parser.parse_args()
    print("同名\t甲\t位置甲\t乙\t位置乙\t甲引文\t乙引文" if args.overlap else "同名\t位置\t人物\t引文")
    for row in candidates(args.overlap):
        print(*row, sep="\t")
