"""补漏：根据对校差异，从备选底本取出主底本缺失的文字，生成简体阶段校勘记条目（scripts/jiaokan_jian.tsv 格式）。
只输出候选，不直接修改；审核后用 --apply 追加到 jiaokan_jian.tsv。

用法: python3 scripts/bulou.py 书名 卷 [卷...] [--min 20] [--apply]
- 插入点在段中：生成“插入”条目（锚点＝插入点之前的若干字）。
- 缺文 ≥100 字且插入点在段首：生成“插入段”条目（作为新段落插在该段之前）。
"""
import argparse, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from corpus import ROOT, juan_list
from duijiao import norm_map, load_backup
import diff_match_patch as dmp_mod

PUNCT_AFTER = "，。；：、？！”’）」』》〉"


def locate(M, B, i):
    """主底本第 i 卷在备选本规范化全文 B 中的起点（同 duijiao.py 的做法）"""
    def start(s, cur=0):
        for off in range(0, min(len(s), 400), 20):
            key = s[off:off + 14]
            if len(key) < 8:
                return -1
            k = B.find(key, cur)
            if k >= 0:
                return max(cur, k - off)
        return -1
    st = start(M[i][2])
    en = len(B)
    for x in M[i + 1:]:
        e = start(x[2], st + 1) if st >= 0 else -1
        if e > st:
            en = e; break
    return st, en


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("book"); ap.add_argument("juans", nargs="+")
    ap.add_argument("--min", type=int, default=20); ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    B_raw = load_backup(a.book)
    B, Bidx = norm_map(B_raw)
    M = []
    for j, title, paras in juan_list(a.book):
        s, pos = [], []                      # pos[i] = (段号, 段内原文位置)
        for pn, p in enumerate(paras, 1):
            if (pn == 1 and len(p) <= 40) or "｜" in p:
                continue
            n, idx = norm_map(p)
            s.append(n); pos += [(pn, x) for x in idx]
        M.append((j, title, "".join(s), pos, paras))
    rows = []
    dmp = dmp_mod.diff_match_patch(); dmp.Diff_Timeout = 30
    for i, (j, title, s, pos, paras) in enumerate(M):
        if j not in a.juans:
            continue
        st, en = locate(M, B, i)
        if st < 0:
            print(f"卷{j}：未能在备选本中定位", file=sys.stderr); continue
        diffs = dmp.diff_main(s, B[st:en], False)
        dmp.Diff_EditCost = 12
        dmp.diff_cleanupEfficiency(diffs)   # 只合并零碎的小段相同字；不用语义合并，以免整体挪动插入点
        mpos, bpos = 0, st
        for op, t in diffs:
            if op == 0:
                mpos += len(t); bpos += len(t); continue
            if op == -1:
                mpos += len(t); continue
            # op == 1：主缺
            if len(t) >= a.min:
                b0 = Bidx[bpos]; b1 = Bidx[bpos + len(t) - 1] + 1
                while b1 < len(B_raw) and B_raw[b1] in PUNCT_AFTER:
                    b1 += 1
                text = re.sub(r"\s*\n\s*", "‖", B_raw[b0:b1].strip())
                if mpos < len(pos):
                    pn, off = pos[mpos]
                else:
                    pn, off = pos[-1][0], len(paras[pos[-1][0] - 1])
                para = paras[pn - 1]
                # 插入点：主底本第 mpos 个规范化字之前；段内偏移 off 之前若有标点，插在标点之后
                if mpos > 0 and pos[mpos - 1][0] == pn:
                    off = pos[mpos - 1][1] + 1
                    while off < len(para) and para[off] in PUNCT_AFTER:
                        off += 1
                else:
                    off = 0
                if off == 0 and len(t) >= 100:
                    rows.append([a.book, j, str(pn), str(pn), "插入段", text,
                                 f"TLS 漏文（对校主缺{len(t)}字），据备选本补入为新段，插在第{pn}段之前"])
                else:
                    k = 6
                    while k < off and para[:off].count(para[off - k:off]) > 1:
                        k += 2
                    anchor = para[max(0, off - k):off]
                    rows.append([a.book, j, str(pn), str(pn), "插入", f"{anchor}→{text.replace('‖', '')}",
                                 f"TLS 漏文（对校主缺{len(t)}字），据备选本补入"])
            bpos += len(t)
    for r in rows:
        print(f"卷{r[1]}·{r[2]} {r[4]}：{r[5][:70]}{'…' if len(r[5]) > 70 else ''}（{len(r[5])}字）")
    print(f"共 {len(rows)} 条候选", file=sys.stderr)
    if a.apply:
        with open(ROOT / "scripts" / "jiaokan_jian.tsv", "a", encoding="utf-8") as f:
            for r in rows:
                f.write("\t".join(r) + "\n")
        print("已追加到 scripts/jiaokan_jian.tsv", file=sys.stderr)


if __name__ == "__main__":
    main()
