"""在批次脚本中替换某人 W(...) 调用里的某个关键字参数（main/huxian/pingping/houshi）。"""
import re
def find_call(s, nm):
    i = s.index(f'W("{nm}"')
    d, k = 0, i + 1
    while True:
        ch = s[k]
        if ch in "([{": d += 1
        elif ch in ")]}":
            d -= 1
            if d == 0: return i, k + 1
        elif ch == '"':
            k = s.index('"', k + 1)
        k += 1
def set_kw(s, nm, kw, new):
    i, j = find_call(s, nm)
    call = s[i:j]
    m = re.search(r'(?<=[\s,(])' + kw + r'=', call)
    if not m:   # 加在最后的 ) 前
        call2 = call[:-1] + f", {kw}={new})"
        return s[:i] + call2 + s[j:]
    a = m.end(); d = 0; k = a
    while True:
        ch = call[k]
        if ch in "([{": d += 1
        elif ch in ")]}":
            if d == 0: break
            d -= 1
        elif ch == ',' and d == 0: break
        elif ch == '"': k = call.index('"', k + 1)
        k += 1
    return s[:i] + call[:a] + new + call[k:] + s[j:]
