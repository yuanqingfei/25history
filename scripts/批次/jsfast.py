"""加速：底本读取缓存与全史扫描预筛（结果与 scan.scan 相同）。须在 jskit 之前 import。亦可作外壳：python3 scripts/批次/jsfast.py 脚本 参数…"""
import sys, re, runpy
from pathlib import Path
from functools import lru_cache
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import corpus
corpus._read = lru_cache(None)(corpus._read)
corpus.juan_list = lru_cache(None)(corpus.juan_list)
import scan as _s
_s.juan_list = corpus.juan_list
_orig = _s.scan


@lru_cache(None)
def _joined(b):
    return [(j, "\n".join(ps)) for j, t, ps in corpus.juan_list(b)]


def scan(path, include_checked=False):
    import yaml
    meta = yaml.safe_load(Path(path).read_text(encoding="utf-8").split("---\n", 2)[1])
    terms = set(meta.get("检索词") or [meta["姓名"]] + [a for a in (meta.get("别称") or []) if len(a) >= 2])
    full = corpus.juan_list
    def fast(b):
        return [x for x, (j, t) in zip(full(b), _joined(b)) if any(w in t for w in terms)]
    _s.juan_list = fast
    try:
        return _orig(path, include_checked)
    finally:
        _s.juan_list = full


_s.scan = scan
if __name__ == "__main__":
    sys.argv = sys.argv[1:]
    sys.path.insert(0, str(Path(sys.argv[0]).resolve().parent))
    runpy.run_path(sys.argv[0], run_name="__main__")
