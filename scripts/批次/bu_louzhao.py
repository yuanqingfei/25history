"""补录漏收（2027-01 查漏收：检索词未含本名者按本名重搜，逐条看过）。清单见 bu_louzhao.tsv；可重复运行。"""
import sys, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import scanreview

by = collections.defaultdict(lambda: {"后世": [], "互见": [], "排除": "无"})
for f, kind, line in (l.split("\t") for l in (Path(__file__).with_suffix(".tsv")).read_text(encoding="utf-8").splitlines()):
    by[f][kind].append(line)
n = 0
for f, d in by.items():
    p = ROOT / f
    n += scanreview.patch(p, d)
    scanreview.sync_juans(p)
print("补录改动", n, "人")
