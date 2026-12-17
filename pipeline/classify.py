# pipeline/classify.py
"""
Auto-assign class labels to rows during reduction.

Usable standalone (`assign_classes(df, method=...)`) or via
`reduce_to_2d(..., assign_class=<method>)`.
"""
from __future__ import annotations

from typing import Callable, Dict, Optional
import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Individual classifiers  (each returns array-like of string labels, len=N)
# ---------------------------------------------------------------------------
def _quadrant(df, arousal_col="Arousal", valence_col="Valence",
              arousal_thresh=0.5, valence_thresh=0.5):
    a = pd.to_numeric(df.get(arousal_col), errors="coerce").to_numpy()
    v = pd.to_numeric(df.get(valence_col), errors="coerce").to_numpy()
    out = np.full(len(df), "Q?", dtype=object)
    for i, (ai, vi) in enumerate(zip(a, v)):
        if np.isnan(ai) or np.isnan(vi):
            continue
        if ai >= arousal_thresh and vi >= valence_thresh:   out[i] = "Q1"
        elif ai >= arousal_thresh and vi < valence_thresh:  out[i] = "Q2"
        elif ai < arousal_thresh and vi < valence_thresh:   out[i] = "Q3"
        else:                                               out[i] = "Q4"
    return out


def _quadrant_median(df, arousal_col="Arousal", valence_col="Valence"):
    a = pd.to_numeric(df.get(arousal_col), errors="coerce")
    v = pd.to_numeric(df.get(valence_col), errors="coerce")
    return _quadrant(df, arousal_col, valence_col,
                     arousal_thresh=a.median(), valence_thresh=v.median())


def _quantile_bins(df, cols=("Arousal", "Valence"), n_bins=2):
    """Quantile-binned label per row, e.g. n_bins=2 on A/V -> 'B0_1'..'B1_1'."""
    codes, null_mask = [], np.zeros(len(df), dtype=bool)
    for c in cols:
        s = pd.to_numeric(df.get(c), errors="coerce")
        null_mask |= s.isna().to_numpy()
        ranks = s.rank(method="first").to_numpy()
        if n_bins <= 1:
            b = np.zeros(len(df), dtype=int)
        else:
            b = pd.qcut(ranks, q=n_bins, labels=False, duplicates="drop")
            b = np.asarray(b, dtype=int)
        codes.append(b)
    codes = np.stack(codes, axis=1)
    labels = np.array(
        [f"B{'_'.join(map(str, row))}" for row in codes], dtype=object
    )
    labels[null_mask] = "B?"
    return labels


def _sklearn_cluster(df, embeddings, algorithm, **kwargs):
    if embeddings is None:
        raise ValueError(
            f"method '{algorithm}' needs an embeddings matrix, got None"
        )
    X = np.asarray(embeddings, dtype=float)
    rs = kwargs.pop("random_state", 42)
    n = len(X)

    if algorithm in ("kmeans", "gmm", "agglomerative", "spectral"):
        default_k = min(8, max(2, n // 20))
        k_key = "n_components" if algorithm == "gmm" else "n_clusters"
        k = kwargs.pop(k_key, kwargs.pop("n_clusters", default_k))
        k = max(2, min(int(k), n))

    if algorithm == "kmeans":
        from sklearn.cluster import KMeans
        labels = KMeans(n_clusters=k, random_state=rs,
                        n_init=kwargs.pop("n_init", 10), **kwargs).fit_predict(X)
    elif algorithm == "gmm":
        from sklearn.mixture import GaussianMixture
        labels = GaussianMixture(n_components=k, random_state=rs,
                                 **kwargs).fit_predict(X)
    elif algorithm == "dbscan":
        from sklearn.cluster import DBSCAN
        labels = DBSCAN(**kwargs).fit_predict(X)
    elif algorithm == "agglomerative":
        from sklearn.cluster import AgglomerativeClustering
        labels = AgglomerativeClustering(n_clusters=k, **kwargs).fit_predict(X)
    elif algorithm == "spectral":
        from sklearn.cluster import SpectralClustering
        labels = SpectralClustering(n_clusters=k, random_state=rs,
                                    **kwargs).fit_predict(X)
    else:
        raise ValueError(f"Unknown clustering algorithm: {algorithm!r}")

    return np.array(
        ["noise" if l == -1 else f"C{l}" for l in labels], dtype=object
    )


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------
_CLASSIFIERS: Dict[str, Callable] = {
    "quadrant":        _quadrant,
    "quadrant_median": _quadrant_median,
    "quantile":        _quantile_bins,
    "kmeans":          lambda df, emb, **kw: _sklearn_cluster(df, emb, "kmeans", **kw),
    "gmm":             lambda df, emb, **kw: _sklearn_cluster(df, emb, "gmm", **kw),
    "dbscan":          lambda df, emb, **kw: _sklearn_cluster(df, emb, "dbscan", **kw),
    "agglomerative":   lambda df, emb, **kw: _sklearn_cluster(df, emb, "agglomerative", **kw),
    "spectral":        lambda df, emb, **kw: _sklearn_cluster(df, emb, "spectral", **kw),
}

AVAILABLE_METHODS = sorted(_CLASSIFIERS.keys())


def assign_classes(
    df: pd.DataFrame,
    method: str | Callable = "kmeans",
    embeddings: Optional[np.ndarray] = None,
    class_col: str = "auto_class",
    **kwargs,
) -> pd.Series:
    """
    Compute one class label per row.

    Parameters
    ----------
    df         : metadata DataFrame (Arousal/Valence for quadrant/quantile)
    method     : name from `AVAILABLE_METHODS`, `"none"`, or a callable
                 `fn(df, embeddings=..., **kwargs) -> array-like`
    embeddings : (N, D) matrix — used by clustering methods
    class_col  : name of the returned Series
    **kwargs   : forwarded to the classifier (e.g. n_clusters=6)

    Returns
    -------
    pd.Series of string labels aligned with `df.index`, name=class_col.
    """
    n = len(df)

    if method is None or (isinstance(method, str) and method.lower() == "none"):
        return pd.Series([None] * n, index=df.index, name=class_col, dtype=object)

    if callable(method):
        labels = method(df, embeddings=embeddings, **kwargs)
    else:
        fn = _CLASSIFIERS.get(method.lower())
        if fn is None:
            raise ValueError(
                f"Unknown assign_class method {method!r}. "
                f"Available: {AVAILABLE_METHODS}"
            )
        labels = fn(df, embeddings, **kwargs)

    labels = np.asarray(labels)
    if len(labels) != n:
        raise ValueError(
            f"classifier returned {len(labels)} labels for {n} rows"
        )
    return pd.Series(labels, index=df.index, name=class_col, dtype=object)


# ---------------------------------------------------------------------------
# Smoke test:  python -m pipeline.classify
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    df = pd.DataFrame({
        "Arousal": [0.1, 0.9, 0.3, 0.85, 0.5],
        "Valence": [0.2, 0.8, 0.4, 0.15, 0.7],
    })
    rng = np.random.default_rng(0)
    emb = rng.normal(size=(5, 32))

    for m in AVAILABLE_METHODS:
        kw = {"n_clusters": 2} if m in ("kmeans", "gmm", "agglomerative", "spectral") else {}
        print(f"{m:16s} ->", list(assign_classes(df, m, embeddings=emb, **kw)))