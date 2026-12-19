"""D30: pickle cache for slow source reads (GML, GPKG, BDOT, xlsx). Valid while the cache file is newer than the source."""
import hashlib
import pickle
from pathlib import Path

DIR = Path("output/cache")


def cached(fn, src, *args, **kw):
    """fn(src, *args, **kw), memoised on disk per (function, source, arguments)."""
    key = hashlib.sha1(repr((fn.__module__, fn.__qualname__, str(src), args, sorted(kw.items()))).encode()).hexdigest()[:16]
    f = DIR / f"{Path(str(src)).stem}_{key}.pkl"
    if f.exists() and f.stat().st_mtime >= Path(str(src)).stat().st_mtime:
        return pickle.loads(f.read_bytes())
    out = fn(src, *args, **kw)
    DIR.mkdir(parents=True, exist_ok=True)
    f.write_bytes(pickle.dumps(out, protocol=pickle.HIGHEST_PROTOCOL))
    return out
