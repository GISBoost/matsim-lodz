"""D30: free-flow shortest-path rows (scipy dijkstra) for many source nodes in worker processes; scipy holds the GIL, threads do not help.

Workers get the graph once (initializer). plans.py is a plain script, so it is hidden from the spawn start method while the pool
starts (spawn would re-run its top-level code in every worker).
"""
import os
import sys

import numpy as np
from scipy.sparse.csgraph import dijkstra

_G = None


def _init(g):
    global _G
    _G = g


def _rows(idx):
    return idx, dijkstra(_G, directed=True, indices=idx)


def rows(g, sources, procs=None):
    """{source: distance row} for the given source indices; rows equal to dijkstra(g, indices=i) one by one."""
    from multiprocessing import get_context
    sources = list(sources)
    if not sources:
        return {}
    procs = procs or max(1, (os.cpu_count() or 2) - 1)
    chunks = [sources[k::procs * 4] for k in range(procs * 4)]
    chunks = [c for c in chunks if c]
    main = sys.modules["__main__"]
    f = main.__dict__.pop("__file__", None)  # spawn must not re-import the calling script
    try:
        with get_context("spawn").Pool(procs, initializer=_init, initargs=(g,)) as pool:
            out = {}
            for idx, r in pool.imap_unordered(_rows, chunks):
                r = np.atleast_2d(r)
                for i, row in zip(idx, r):
                    out[i] = row
            return out
    finally:
        if f is not None:
            main.__file__ = f
