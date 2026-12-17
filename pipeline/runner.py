from pathlib import Path
import numpy as np
import pandas as pd

from reduction import reduce_to_2d


def build_feature_table(dataset, encoder, cache_dir=None):
    df = dataset.load()
    paths = df["audio_path"].tolist()

    if cache_dir is not None:
        cache_dir = Path(cache_dir)
        cache_dir.mkdir(parents=True, exist_ok=True)
        cache_file = cache_dir / f"{encoder.name}.npz"
        if cache_file.exists():
            embeddings = np.load(cache_file)["embeddings"]
        else:
            embeddings = encoder.encode_batch(paths)
            np.savez(cache_file, embeddings=embeddings)
    else:
        embeddings = encoder.encode_batch(paths)

    emb_df = pd.DataFrame(
        embeddings,
        columns=encoder.embedding_columns(embeddings.shape[1]),
        index=df.index,
    )
    return pd.concat([df, emb_df], axis=1)


def run_pipeline(
    dataset,
    encoder,
    method="tsne",
    scale=True,
    random_state=42,
    cache_dir=None,
    **reduce_kwargs,
):
    table = build_feature_table(dataset, encoder, cache_dir=cache_dir)

    embedding_cols = [
        c for c in table.columns if c.startswith(f"{encoder.name}_")
    ]
    skip_cols = [c for c in dataset.skip_columns if c in table.columns]

    return reduce_to_2d(
        table,
        metadata_cols=dataset.metadata_columns,
        reduce_cols=embedding_cols,
        skip_cols=skip_cols,
        method=method,
        scale=scale,
        random_state=random_state,
        **reduce_kwargs,
    )