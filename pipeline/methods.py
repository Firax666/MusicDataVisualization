def reduce_2d(X, method, kwargs):
    if callable(method):
        return method(X, **kwargs)

    name = method.lower()
    kwargs = dict(kwargs)

    if name == "pca":
        from sklearn.decomposition import PCA
        return PCA(n_components=2, **kwargs).fit_transform(X)

    if name == "tsne":
        from sklearn.manifold import TSNE
        kwargs.setdefault("init", "pca")
        kwargs.setdefault("perplexity", min(30, max(5, len(X) // 10)))
        return TSNE(n_components=2, **kwargs).fit_transform(X)

    if name == "umap":
        try:
            import umap
        except ImportError as e:
            raise ImportError(
                "UMAP requires `pip install umap-learn`"
            ) from e
        return umap.UMAP(n_components=2, **kwargs).fit_transform(X)

    raise ValueError(f"Unknown method: {method!r}")