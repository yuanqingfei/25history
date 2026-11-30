"""把 Kanripo（kanripo/KR2a00xx，文渊阁四库全书本，无标点）导入为 sources/_备/<书名>/NNN.md，供对校使用。
每个 KR 文件一卷：去掉 org 头、<pb:...> 页码、¶ 行标、圆括号中的双行小注（注文），按原有空行分段。
用法: python3 scripts/import_kanripo.py <KR仓库目录> <书名>
"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from corpus import SOURCES

src, book = Path(sys.argv[1]), sys.argv[2]
out = SOURCES / "_备" / book
out.mkdir(parents=True, exist_ok=True)
for f in out.glob("*"):
    f.unlink()
n = 0
for f in sorted(src.glob("*_[0-9][0-9][0-9]*.txt")):
    num = re.search(r"_(\d{3})", f.name)[1]
    if num == "000":
        continue
    text = f.read_text(encoding="utf-8")
    lines = [l for l in text.splitlines() if not l.startswith("#")]
    text = "\n".join(lines)
    text = re.sub(r"<pb:[^>]*>", "", text).replace("¶", "")
    text = re.sub(r"\([^()]*\)", "", text)          # 双行小注（注文、考证）写在圆括号里，去掉
    text = re.sub(r"<[^>]+>", "", text)
    paras = [re.sub(r"\s+", "", p) for p in re.split(r"\n\s*\n", text)]
    paras = [p for p in paras if p]
    (out / f"{num}.md").write_text(f"# {f.stem}\n\n" + "\n\n".join(paras) + "\n", encoding="utf-8")
    n += 1
print(f"{book}：四库本 {n} 卷 → sources/_备/{book}/")
