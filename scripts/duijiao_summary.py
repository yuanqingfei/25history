"""汇总 docs/对校/<书>.md，生成 docs/对校/README.md 总览。"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from corpus import ROOT

D = ROOT / "docs" / "对校"
BEI = {l.split("\t")[0]: l.split("\t")[3] for l in (ROOT / "scripts" / "dibens.tsv").read_text(encoding="utf-8").splitlines()
       if l and not l.startswith("#")}
KIND = {"wenku": "维基文库整理本", "daizhige": "殆知阁（简体）", "kanripo": "四库全书本（无标点）"}
order = [l.split("\t")[0] for l in (ROOT / "scripts" / "dibens.tsv").read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")]
rows = []
for b in order:
    f = D / f"{b}.md"
    if not f.exists():
        continue
    lines = f.read_text(encoding="utf-8").splitlines()
    det = [l for l in lines if re.search(r"\| 主(缺|多) \|.*字）", l)]
    n = lambda l: int(re.search(r"（(\d+)字）", l)[1])
    q = [l for l in det if "主缺" in l]; d = [l for l in det if "主多" in l]
    qb = [l for l in q if n(l) >= 50]; db = [l for l in d if n(l) >= 50]
    un = re.search(r"未能对齐的卷：([^。*]*)", "\n".join(lines))
    rows.append(f"| [{b}]({b}.md) | {KIND.get(BEI.get(b, '').split(':')[0], '')} | {len(q)} | {len(qb)}（{sum(map(n, qb))}字） | {len(d)} | {len(db)}（{sum(map(n, db))}字） | {un[1].strip() if un else ''} |")
txt = f"""# 对校总览

主底本与备选底本逐卷比对的结果，由 `scripts/duijiao.py <书名>` 生成各书报告，`scripts/duijiao_summary.py` 生成本页。

- **主缺**：备选本有、主底本没有的连续文字（≥6 字）。最可能是主底本漏文，例如 TLS 把正文误标成注文而丢失。
- **主多**：主底本有、备选本没有的连续文字。可能是备选本漏文，也可能是主底本混入了非正文（注文、校勘记、他书文字）。
- 比较前两本都做规范化：繁转简、只保留汉字；表格行不比较；备选本的注文已尽量去掉（四库本的双行小注、chtxt 的注文行）。
- 不同备选本质量不同：四库本有避讳改字、辽金元人名改译，殆知阁本有缺卷和讹字，所以“主缺/主多”不全是主底本的错，需要逐条判断。
- `scripts/verify.py` 会对“引文所在段落在对校报告中有差异”的情况发出警告：引用前请先核对该段。

## 已处理

| 问题 | 处理 |
|---|---|
| TLS 篇名段后混入注文（史记集解/索隐/正义 41 卷，汉书师古曰 25 卷） | `import_tls.py` 规则清理，只留篇名 |
| TLS 混入点校本校勘记段（汉书） | `import_tls.py` 规则删除 |
| TLS 汉书卷6第64—87段为《明史》文字，武帝纪元朔至元鼎纪事缺失 | `scripts/jiaokan_jian.tsv` 据殆知阁本替换 |
| TLS 汉书卷100上“当秦之末……”误入颜注 | `scripts/jiaokan.tsv` 据 TLS 注文移回 |
| TLS 旧五代史正文混入清人辑佚的案语、粘签、出处（半角括号内，4281 处） | `import_tls.py` 规则删除（只对旧五代史） |
| TLS 汉书卷22礼乐志郊祀歌等歌辞、卷30艺文志六略书目大段误入注文而丢失 | `scripts/bulou.py` 据殆知阁本补入 62 条（`jiaokan_jian.tsv`），补后两卷与备选本基本一致 |

## 各书统计

| 书 | 备选本 | 主缺 | 其中≥50字 | 主多 | 其中≥50字 | 未对齐的卷 |
|---|---|---|---|---|---|---|
""" + "\n".join(rows) + """

## 下一步

按书逐条审核“≥50字”的差异：确认为主底本错误的，记入校勘记（`scripts/jiaokan.tsv` 繁体阶段 / `scripts/jiaokan_jian.tsv` 简体阶段）并注明依据；确认为备选本问题的，可在报告中标注忽略。写传时以 `verify.py` 的对校警告为准，引用到的段落优先审核。
"""
(D / "README.md").write_text(txt, encoding="utf-8")
print(f"对校总览：{len(rows)} 部 → docs/对校/README.md")
