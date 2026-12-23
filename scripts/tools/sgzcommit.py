"""按卷提交：sgzcommit.py 起卷 止卷 ——每卷一个提交（人物表、批次脚本、本卷新编号的人物文件），其余公共改动并入最后一卷；随后推送。
批次号＝卷号+346。README 表格行与提交说明由人物表自动生成。"""
import sys, re, subprocess, os
from pathlib import Path
R = Path(__file__).resolve().parents[2]; os.chdir(R)
a, b = int(sys.argv[1]), int(sys.argv[2])
def git(*x): return subprocess.run(["git", "-c", "core.quotepath=false", "-c", "user.name=Claude", "-c", "user.email=noreply@anthropic.com", *x], check=True, capture_output=True, text=True).stdout
rd = R / "scripts/批次/README.md"
ids = {}
for f in (R / "人物/三国志").glob("*.md"):
    ids.setdefault(int(re.search(r"^id: SGZ(\d+)|^id: ", f.read_text(encoding="utf-8")[:60], re.M).group(1) or 0), []).append(str(f.relative_to(R)))
for j in range(a, b + 1):
    bt = R / f"scripts/批次/batch{j+346}.py"; src = bt.read_text(encoding="utf-8")
    title = re.search(r"run\(%d, \"([^\"]+)\"" % j, src).group(1)
    ro = R / f"人物/三国志/_{title}人物表.tsv"
    old = git("show", f"HEAD:{ro.relative_to(R)}") if subprocess.run(["git", "cat-file", "-e", f"HEAD:{ro.relative_to(R)}"], capture_output=True).returncode == 0 else ""
    built = [l.split("\t")[1] for l in ro.read_text(encoding="utf-8").splitlines()[1:] if "\t已立传\t人物/三国志" in l]
    news = re.search(r'NEW = """(.*?)"""', src, re.S).group(1)
    nn = [n for n in (l.split("|")[0].strip() for l in news.splitlines()) if n and not n.startswith("//")]
    main = [l.split("|")[0].strip() for l in news.splitlines() if "|字=" in l][:10] or nn[:8]
    row = f"| batch{j+346} | | {j+346} | 三国志卷{j} {title} | 新立{len(nn)}人；{'、'.join(re.sub('（.*', '', x) for x in main)}等 | |"
    t = rd.read_text(encoding="utf-8")
    if f"| batch{j+346} |" not in t:
        L = t.split("\n"); k = max(i for i, l in enumerate(L) if re.match(r"^\| batch\d+ \|", l)); L.insert(k + 1, row); rd.write_text("\n".join(L), encoding="utf-8")
    if j == b: git("add", "-A")
    else: git("add", str(rd), str(bt), str(ro), *ids.get(j, []))
    git("commit", "-qm", f"三国志卷{j} {title}：新立{len(nn)}人（{'、'.join(re.sub('（.*', '', x) for x in main)}等）")
subprocess.run(["git", "fetch", "-q", "origin", "main"], check=True)
r = subprocess.run(["git", "-c", "user.name=Claude", "-c", "user.email=noreply@anthropic.com", "rebase", "-q", "origin/main"], capture_output=True, text=True)
if r.returncode: raise SystemExit("rebase 冲突：" + r.stdout[-400:] + r.stderr[-400:])
print(subprocess.run(["git", "-c", "push.negotiate=true", "push", "-q"], capture_output=True, text=True).stderr[-300:])
print(git("log", "--oneline", f"-{b-a+1}"))
