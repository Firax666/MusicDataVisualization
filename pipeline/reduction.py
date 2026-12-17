import pandas as pd
from sklearn.preprocessing import StandardScaler

from .preprocess import build_matrix
from .methods import reduce_2d


def reduce_to_2d(
    dataset,
    metadata_cols=None,
    reduce_cols=None,
    skip_cols=None,
    method="pca",
    scale=True,
    random_state=42,
    **method_kwargs,
) -> pd.DataFrame:
    metadata_cols = list(metadata_cols or [])
    reduce_cols = list(reduce_cols or [])
    skip_cols = list(skip_cols or [])

    df = dataset if isinstance(dataset, pd.DataFrame) else pd.DataFrame(dataset)

    missing = (set(metadata_cols) | set(reduce_cols) | set(skip_cols)) - set(df.columns)
    if missing:
        raise ValueError(f"Columns not found in dataset: {sorted(missing)}")

    overlap = (
        (set(metadata_cols) & set(reduce_cols))
        | (set(metadata_cols) & set(skip_cols))
        | (set(reduce_cols) & set(skip_cols))
    )
    if overlap:
        raise ValueError(f"Columns assigned to multiple roles: {sorted(overlap)}")

    if not reduce_cols:
        reduce_cols = [
            c for c in df.columns
            if c not in metadata_cols and c not in skip_cols
        ]
    if not reduce_cols:
        raise ValueError("No columns selected for reduction")

    X = build_matrix(df[reduce_cols])
    if scale:
        X = StandardScaler().fit_transform(X)

    if isinstance(method, str) and "random_state" not in method_kwargs:
        method_kwargs["random_state"] = random_state

    coords = reduce_2d(X, method, method_kwargs)

    out = pd.DataFrame(coords, columns=["dim_1", "dim_2"], index=df.index)
    for col in metadata_cols:
        out[col] = df[col].to_numpy()
    return out