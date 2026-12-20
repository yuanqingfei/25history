"""人物文件头部（YAML）的小改动：补别称、异文、检索词，改备注。按行文本修改，保持原有字段次序；重复运行不会重复添加。
alias(文件名, 别称, 异文=None, 检索=False, book="史记")；setnote(文件名, 备注, book="史记")"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _path(name, book):
    p = ROOT / "人物" / book / f"{name}.md"
    if not p.exists():
        p = next((ROOT / "人物").glob(f"*/{name}.md"))
    return p


def _split(p):
    s = p.read_text(encoding="utf-8")
    i = s.index("\n---\n", 4)
    return s[:i], s[i:]


def _addlist(head, key, val, after):
    m = re.search(rf"^{key}: \[(.*)\]$", head, re.M)
    if m:
        items = [x.strip() for x in m.group(1).split(",") if x.strip()]
        if val in items:
            return head
        return head[:m.start()] + f"{key}: [{', '.join(items + [val])}]" + head[m.end():]
    m = re.search(rf"^{after}: .*$", head, re.M)
    return head[:m.end()] + f"\n{key}: [{val}]" + head[m.end():]


def alias(name, al, yiwen=None, 检索=False, book="史记"):
    p = _path(name, book)
    head, rest = _split(p)
    head = _addlist(head, "别称", al, "姓名")
    if 检索:
        head = _addlist(head, "检索词", al, "已查")
    if yiwen:
        m = re.search(r"^异文: (.*)$", head, re.M)
        if not m:
            head += f"\n异文: {yiwen}"
        elif yiwen not in m.group(1):
            head = head[:m.end()] + "；" + yiwen + head[m.end():]
    p.write_text(head + rest, encoding="utf-8")


def setnote(name, note, book="史记"):
    p = _path(name, book)
    head, rest = _split(p)
    head = re.sub(r"^备注: .*$", lambda m: f"备注: {note}", head, count=1, flags=re.M)
    p.write_text(head + rest, encoding="utf-8")


def setfield(name, key, value, book="史记", after=None):
    """设置（或新增）单行字段；value 为字符串。after：新增时插在哪个字段之后（默认末尾）"""
    p = _path(name, book)
    head, rest = _split(p)
    m = re.search(rf"^{key}: .*$", head, re.M)
    if m:
        head = head[:m.start()] + f"{key}: {value}" + head[m.end():]
    elif after:
        m = re.search(rf"^{after}: .*$", head, re.M)
        head = head[:m.end()] + f"\n{key}: {value}" + head[m.end():]
    else:
        head += f"\n{key}: {value}"
    p.write_text(head + rest, encoding="utf-8")


def setdie(name, 公元, 纪年, 推算, 依据, book="史记"):
    """卒年：替换“生卒”块中的“卒”"""
    import yaml
    p = _path(name, book)
    head, rest = _split(p)
    blk = yaml.dump({"卒": {"公元": 公元, "原文纪年": 纪年, "推算": 推算, "依据": list(依据)}}, allow_unicode=True, sort_keys=False, width=1000)
    blk = "".join("  " + ln + "\n" for ln in blk.splitlines())
    head = re.sub(r"^  卒: null\n|^  卒:\n(?:    .*\n|    - .*\n)+", lambda m: blk, head + "\n", count=1, flags=re.M).rstrip("\n")
    p.write_text(head + rest, encoding="utf-8")
