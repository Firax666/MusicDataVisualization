import numpy as np
import pandas as pd
from sklearn.preprocessing import OneHotEncoder


def build_matrix(df: pd.DataFrame) -> np.ndarray:
    num_cols = df.select_dtypes(include="number").columns.tolist()
    cat_cols = [c for c in df.columns if c not in num_cols]

    parts = []
    if num_cols:
        num = df[num_cols].astype(float)
        num = num.fillna(num.mean())
        parts.append(num.to_numpy())

    if cat_cols:
        try:
            enc = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
        except TypeError:
            enc = OneHotEncoder(handle_unknown="ignore", sparse=False)
        cat = df[cat_cols].fillna("__NA__").astype(str)
        parts.append(enc.fit_transform(cat))

    if not parts:
        raise ValueError("No columns available for reduction")
    return np.hstack(parts)