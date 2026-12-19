"""D30: free-flow shortest-path rows (scipy dijkstra) for many source nodes in worker processes; scipy holds the GIL, threads do not help.

Workers get the graph once (initializer) and write rows straight into shared memory (no pickling of GB-sized results).
plans.py is a plain script, so it is hidden from the spawn start method while the pool starts (spawn would re-run its
top-level code in every worker).
"""
import os
import sys
from multiprocessing import shared_memory

import numpy as np
from scipy.sparse.csgraph import dijkstra

_G = None
_POOL = None
_KEEP = []  # shared blocks stay alive while the caller holds views into them


def _init(path):
    global _G
    from scipy.sparse import load_npz
    _G = load_npz(path)


def _rows(task):
    name, shape, pos, idx = task
    shm = shared_memory.SharedMemory(name=name)
    try:
        np.ndarray(shape, np.float64, buffer=shm.buf)[pos] = np.atleast_2d(dijkstra(_G, directed=True, indices=idx))
    finally:
        shm.close()
    return len(idx)


def start(g, procs=None):
    """Start the worker pool for graph g (call early: workers import scipy while the caller keeps working)."""
    from multiprocessing import get_context
    global _POOL
    if _POOL is None or _POOL[0] is not g:  # one pool per graph: worker start-up (spawn) is paid once per run
        main = sys.modules["__main__"]
        f = main.__dict__.pop("__file__", None)  # spawn must not re-import the calling script
        import tempfile
        from scipy.sparse import save_npz
        path = os.path.join(tempfile.mkdtemp(), "graph.npz")  # a path, not the graph: spawn would block on pickling it per worker
        save_npz(path, g, compressed=False)
        try:
            _POOL = (g, get_context("spawn").Pool(procs or max(1, (os.cpu_count() or 2) - 1), initializer=_init, initargs=(path,)))
        finally:
            if f is not None:
                main.__file__ = f


def rows(g, sources, procs=None):
    """{source: distance row} for the given source indices; rows equal to dijkstra(g, indices=i) one by one."""
    sources = list(sources)
    if not sources:
        return {}
    start(g, procs)
    procs = _POOL[1]._processes
    shape = (len(sources), g.shape[0])
    shm = shared_memory.SharedMemory(create=True, size=8 * shape[0] * shape[1])
    _KEEP.append(shm)
    arr = np.ndarray(shape, np.float64, buffer=shm.buf)
    k = procs * 4
    tasks = [(shm.name, shape, list(range(j, len(sources), k)), sources[j::k]) for j in range(min(k, len(sources)))]
    assert sum(_POOL[1].map(_rows, tasks)) == len(sources)
    return {s: arr[i] for i, s in enumerate(sources)}


if __name__ == "__main__":  # self-check: shared-memory rows equal single-source dijkstra
    from scipy.sparse import random as sprand
    G = sprand(400, 400, density=0.02, format="csr", random_state=1)
    import sp_pool  # workers must find the functions in an importable module, not in __main__
    r = sp_pool.rows(G, [0, 5, 77, 399], procs=2)
    assert all(np.array_equal(r[i], dijkstra(G, directed=True, indices=i)) for i in r)
    print("ok")
