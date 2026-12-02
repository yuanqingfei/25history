#!/usr/bin/env python3
"""处理网站“待裁定”页提交到 GitHub 的裁定 Issue。

  python3 scripts/caiding_issue.py            列出未处理的裁定 Issue 及其条目（不改动）
  python3 scripts/caiding_issue.py 执行        按条目确认或改判（写 docs/裁定.tsv 与人物文件），并在 Issue 下留言、关闭
  python3 scripts/caiding_issue.py 执行 --不关闭

Issue 标题以“裁定”开头；正文每行一条，如：
  SJ018-030 陈何（现：恶贼）：维持
  SJ019-063 韩泽之（现：小人）：改为普通
  SJ019-063：改为普通 —— 说明文字（“——”后为说明，可省）
"""
import json, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import caiding

REPO = "yuanqingfei/25history"
LINE = re.compile(r"([A-Z]{2}\d{3}-\d{3})[^\n（：:]*(?:（[^）\n]*）)?[：:]\s*(维持|改为?(圣人|君子|普通|小人|恶贼))\s*(?:——\s*(.*))?")


def gh(*args, data=None):
    cmd = ["gh", "api", *args]
    r = subprocess.run(cmd, input=json.dumps(data) if data else None, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr.strip())
    return json.loads(r.stdout) if r.stdout.strip() else None


def issues():
    return [i for i in gh(f"repos/{REPO}/issues?state=open&per_page=100")
            if i["title"].startswith("裁定") and "pull_request" not in i]


def main(a):
    run = a[:1] == ["执行"]
    close = "--不关闭" not in a
    rows, ps = caiding.load(), caiding.people()
    for iss in issues():
        items = [(m.group(1), m.group(3), (m.group(4) or "").strip()) for m in LINE.finditer(iss["body"] or "")]
        print(f"#{iss['number']} {iss['title']}：{len(items)} 条")
        ok, bad, keep, change = [], [], [], []
        for pid, pp, note in items:
            if pid not in ps:
                bad.append(f"{pid}（无此编号或未立传）"); continue
            cur = ps[pid][1]["品评"]
            act = "维持" if not pp or pp == cur else f"改为{pp}"
            print(f"  {pid} {ps[pid][1]['姓名']}：{cur} → {act}" + (f"（{note}）" if note else ""))
            n = f"用户（Issue #{iss['number']}）" + (f"：{note}" if note else "")
            (keep if act == "维持" else change).append((pid, pp, n))
            ok.append(f"{pid} {ps[pid][1]['姓名']}：{act}")
        if run:
            groups = {}
            for pid, _, n in keep:
                groups.setdefault(n, []).append(pid)
            for n, ids in groups.items():      # 维持者按说明分组一次确认
                caiding.main(["确认", *ids, "--说明", n])
            for pid, pp, n in change:
                caiding.main(["改判", pid, pp, "--说明", n])
        if run:
            msg = f"已处理 {len(ok)} 条" + (f"；未能处理：{'、'.join(bad)}" if bad else "") + "。记录见 docs/裁定.tsv。\n\n" + "\n".join(ok)
            gh(f"repos/{REPO}/issues/{iss['number']}/comments", "--input", "-", data={"body": msg})
            if close:
                gh(f"repos/{REPO}/issues/{iss['number']}", "-X", "PATCH", "--input", "-", data={"state": "closed"})


if __name__ == "__main__":
    main(sys.argv[1:])
