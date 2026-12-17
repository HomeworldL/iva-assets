"""Common connected components, triangle selections and local bounds."""

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def components(t):
    # Ignore UV/normal seams. Do not weld across source material slots.
    v, ids = np.unique(t.reshape(-1, 3).round(6), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    edges = (ids.ravel(), ids[:, [1, 2, 0]].ravel())
    graph = coo_matrix((np.ones(ids.size), edges), shape=(len(v), len(v)))
    _, labels = connected_components(graph, directed=False)
    groups = labels[ids[:, 0]]
    return np.split(
        np.argsort(groups, kind="stable"), np.cumsum(np.bincount(groups))[:-1]
    )


def spans(indices):
    """Half-open runs of OBJ face indices in this material slot, starting at zero."""
    cuts = np.flatnonzero(np.diff(indices) != 1) + 1
    return [[int(run[0]), int(run[-1]) + 1] for run in np.split(indices, cuts)]


def unpack(runs):
    return np.concatenate([np.arange(a, b) for a, b in runs])


def bounds(t):
    points = t.reshape(-1, t.shape[-1])
    return np.array([points.min(0), points.max(0)])
