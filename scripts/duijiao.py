"""对校：主底本（sources/<书名>/）与备选底本（sources/_备/<书名>/）逐卷比对，找出成段的异文。

规范化：繁转简（单字）、只保留汉字（去标点、空白、注号、校勘括号、表格分隔符等）。
定位：不依赖两本的卷号对应——用主底本每卷开头的若干字在备选本全文中找到起点，下一卷的起点即本卷终点。
比对：diff-match-patch 逐卷比较；表格行（含“｜”）不参与比较。
输出：docs/对校/<书名>.md
  - 主缺：备选本有、主底本没有的成段文字（≥ 阈值字数）——最可能是主底本的漏文（如 TLS 正文误入注文）
  - 主多：主底本有、备选本没有的成段文字——可能是备选本的漏文，也可能是主底本混入了非正文
用法: python3 scripts/duijiao.py 书名 [--min 6]
"""
import argparse, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from corpus import ROOT, SOURCES, juan_list
import diff_match_patch as dmp_mod
import opencc

_c = opencc.OpenCC("t2s")
T2S = {}
for cp in list(range(0x3400, 0x4DC0)) + list(range(0x4E00, 0xA000)):
    ch = chr(cp); s = _c.convert(ch)
    if len(s) == 1 and s != ch:
        T2S[ch] = s
HAN = re.compile(r"[㐀-䶿一-鿿〇]")


def norm_map(text):
    """→ (规范化串, 每个字在原串中的位置)"""
    out, idx = [], []
    for i, ch in enumerate(text):
        if HAN.match(ch):
            out.append(T2S.get(ch, ch)); idx.append(i)
    return "".join(out), idx


def clean_backup(text):
    text = re.sub(r"<table.*?</table>", "", text, flags=re.S)  # 表格不比较
    text = re.sub(r"^.*｜.*$", "", text, flags=re.M)
    text = re.sub(r"<[^>]+>", "", text)                       # HTML 标签（wenku 表格等）
    text = re.sub(r"^#.*$", "", text, flags=re.M)              # 标题行
    text = re.sub(r"〔[一二三四五六七八九十百〇0-9]+〕", "", text)  # 注号
    text = re.sub(r"^\s*〔[^〕]*〕.*$", "", text, flags=re.M)     # chtxt 的注文行
    return text


def load_backup(book):
    files = sorted((SOURCES / "_备" / book).glob("[0-9]*.md"))
    return "\n".join(clean_backup(f.read_text(encoding="utf-8")) for f in files)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("book"); ap.add_argument("--min", type=int, default=6)
    a = ap.parse_args()
    B_raw = load_backup(a.book)
    B, Bidx = norm_map(B_raw)
    juans = juan_list(a.book)
    # 每卷主底本：非表格段落拼接，记录每个规范化字属于哪一段
    M = []
    for j, title, paras in juans:
        s, owner = [], []
        in_table = False
        for pn, p in enumerate(paras, 1):
            if pn == 1 and len(p) <= 40:
                continue                      # 篇名段：备选本中没有对应文字
            if "｜" in p:
                in_table = True
            if in_table:
                continue                      # 表格及其分表小标题不比较
            n, _ = norm_map(p)
            s.append(n); owner += [pn] * len(n)
        M.append((j, title, "".join(s), owner, paras))
    # 定位各卷在备选本中的起点（单调向前）
    starts, cur = [], 0
    for j, title, s, owner, paras in M:
        pos = -1
        for off in range(0, min(len(s), 400), 20):
            key = s[off:off + 14]
            if len(key) < 8:
                break
            k = B.find(key, cur)
            if k >= 0 and (k - cur) < 2_000_000:
                pos = max(cur, k - off); break
        starts.append(pos)
        if pos >= 0:
            cur = pos + 1
    dmp = dmp_mod.diff_match_patch(); dmp.Diff_Timeout = 20
    rows, summary, unaligned = [], [], []
    for i, (j, title, s, owner, paras) in enumerate(M):
        if not s:
            continue
        st = starts[i]
        if st < 0:
            unaligned.append(j); continue
        en = next((x for x in starts[i + 1:] if x > st), len(B))
        seg = B[st:en]
        diffs = dmp.diff_main(s, seg, False)
        dmp.diff_cleanupSemantic(diffs)
        mpos = 0; nq = nd = 0
        for op, t in diffs:
            if op == 0:
                mpos += len(t); continue
            if len(t) >= a.min:
                pn = owner[min(mpos, len(owner) - 1)]
                kind = "主多" if op == -1 else "主缺"
                rows.append((j, pn, kind, t))
                if op == -1: nd += 1
                else: nq += 1
            if op == -1:
                mpos += len(t)
        summary.append((j, title, len(s), len(seg), nq, nd))
    out = ROOT / "docs" / "对校"; out.mkdir(parents=True, exist_ok=True)
    tot_q = sum(x[4] for x in summary); tot_d = sum(x[5] for x in summary)
    L = [f"# {a.book} 对校报告", "",
         f"主底本：sources/{a.book}/（见 scripts/dibens.tsv）；备选底本：sources/_备/{a.book}/。由 `scripts/duijiao.py` 生成。",
         f"比较的是规范化后的正文用字（繁转简、去标点），表格行不比较。阈值：连续 {a.min} 字以上。", "",
         f"**合计：主缺 {tot_q} 处，主多 {tot_d} 处；未能对齐的卷：{('、'.join(unaligned)) or '无'}。**", "",
         "## 分卷统计", "", "| 卷 | 篇名 | 主底本字数 | 备选本字数 | 主缺 | 主多 |", "|---|---|---|---|---|---|"]
    L += [f"| {j} | {t[:16]} | {m} | {b} | {q or ''} | {d or ''} |" for j, t, m, b, q, d in summary if q or d]
    L += ["", "## 明细", "", "“段”为主底本段号（主缺时为缺文所在位置之后的段）。文字为规范化后的简体、无标点。", "",
          "| 卷 | 段 | 类型 | 文字 |", "|---|---|---|---|"]
    L += [f"| {j} | {pn} | {k} | {t[:120]}{'…' if len(t) > 120 else ''}（{len(t)}字） |" for j, pn, k, t in rows]
    (out / f"{a.book}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"{a.book}：{len(summary)} 卷，主缺 {tot_q}，主多 {tot_d}，未对齐 {len(unaligned)} → docs/对校/{a.book}.md")


if __name__ == "__main__":
    main()
