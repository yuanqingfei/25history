"""列出备注写明亲属、而未收进任何家族的人物，供人工判断是否补入。

用法（仓库根目录）：
    python3 scripts/tools/漏列家族.py 后汉书      只列对方已有家族者（省略书名则全列）
    python3 scripts/tools/漏列家族.py --两无 晋书   列双方都没有家族者，可看能否凑成新家族

侯者年表、王子侯表中只有“某侯元年”相继者（SJ013—022、HS013—020）不列，见编写规范第 6 节。
按姓名找对方，同名异人、“某某之后”、“弟子”会误中，须核原文。
"""
import collections
import glob
import re
import sys

import yaml

R = "长子|次子|少子|庶子|太子|幼子|子|女|孙|曾孙|玄孙|兄|弟|从弟|从兄|从子|兄子|姊|妹|妻|母|父|叔父|季父|祖父|祖|外孙|甥|舅|婿|壻|夫人|妾|夫|后"


def main(argv):
    both = "--两无" in argv
    books = [a for a in argv if not a.startswith("--")]
    ren, xing = {}, collections.defaultdict(set)
    for f in glob.glob("人物/*/*.md"):
        m = yaml.safe_load(open(f, encoding="utf-8").read().split("---\n", 2)[1])
        ren[m["id"]] = (m, f.split("/")[1])
        xing[m["姓名"].split("（")[0]].add(m["id"])
    zu = collections.defaultdict(list)
    for f in glob.glob("家族/*.md"):
        for x in yaml.safe_load(open(f, encoding="utf-8").read().split("---\n")[1])["成员"]:
            zu[x["id"]].append(f[3:-3])
    n = 0
    for i, (m, shu) in sorted(ren.items()):
        if i in zu or (books and shu not in books) or re.match(r"(HS01[3-9]|HS020|SJ01[3-9]|SJ02[0-2])", i):
            continue
        b, hit = str(m.get("备注") or ""), []
        for t in re.findall(r"[^，。；、（）\s]+", b):
            q = re.fullmatch(rf"(.+?)之?({R})", t)
            if not q or q[1].endswith("弟") and q[2] == "子":
                continue
            for a in (q[1], q[1][-4:], q[1][-3:], q[1][-2:]):
                ds = sorted(xing.get(a, set()) - {i})
                if ds:
                    hit.append((a, q[2], sorted({z for d in ds for z in zu.get(d, [])})))
                    break
        if hit and any(h[2] for h in hit) != both:
            n += 1
            print(i, m["姓名"], b[:60], "；".join(f"{a}{r}→{'/'.join(z[:3]) or '无族'}" for a, r, z in hit), sep=" | ")
    print("共", n)


main(sys.argv[1:])
