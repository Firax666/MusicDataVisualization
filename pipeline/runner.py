from pathlib import Path
import sys
import numpy as np
import pandas as pd

from reduction import reduce_to_2d

def build_feature_table(
    dataset,
    encoder,
    cache_dir=None,
    limit=None,
    checkpoint_every=20,
):
    df = dataset.load()
    total = len(df)

    if limit is not None and limit < total:
        df = df.iloc[:limit].reset_index(drop=True)
        print(f"[data] limit={limit} applied ({limit}/{total} rows)")

    paths = df["audio_path"].tolist()
    N = len(paths)

    if cache_dir is None:
        buf = []
        for i, p in enumerate(paths, 1):
            buf.append(encoder.encode(p))
            print(f"[encode] {i}/{N} ({100 * i / N:5.1f}%)", flush=True)
        embeddings = np.stack(buf)
    else:
        cache_dir = Path(cache_dir)
        cache_dir.mkdir(parents=True, exist_ok=True)
        cache_file = cache_dir / f"{encoder.name}.npz"

        embeddings = None
        if cache_file.exists():
            embeddings = np.load(cache_file)["embeddings"]
            print(f"[cache] loaded {embeddings.shape[0]} embeddings from {cache_file}")
            if embeddings.shape[0] > N:
                embeddings = embeddings[:N]

        start = 0 if embeddings is None else embeddings.shape[0]
        if start >= N:
            print(f"[cache] all {N} rows already cached, skipping encode")
        else:
            if start > 0:
                print(f"[encode] resuming at {start}/{N}, {N - start} remaining")
            else:
                print(f"[encode] encoding {N} files (checkpoint every {checkpoint_every})")

            buf = []
            for i in range(start, N):
                buf.append(encoder.encode(paths[i]))
                done = i + 1
                print(f"[encode] {done}/{N} ({100 * done / N:5.1f}%)", flush=True)

                if done % checkpoint_every == 0 or done == N:
                    new = np.vstack(buf)
                    embeddings = (
                        new if embeddings is None
                        else np.vstack([embeddings, new])
                    )
                    buf = []
                    np.savez(cache_file, embeddings=embeddings)
                    print(
                        f"[encode] checkpoint saved at {done}/{N} "
                        f"(cache shape {embeddings.shape})",
                        flush=True,
                    )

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
    limit=None,
    assign_class=None,               # ← NEW
    assign_class_col="auto_class",   # ← NEW
    assign_class_kwargs=None,        # ← NEW
    **reduce_kwargs,
):
    table = build_feature_table(
        dataset, encoder, cache_dir=cache_dir, limit=limit
    )
    embedding_cols = [c for c in table.columns if c.startswith(f"{encoder.name}_")]
    skip_cols = [c for c in dataset.skip_columns if c in table.columns]

    return reduce_to_2d(
        table,
        metadata_cols=dataset.metadata_columns,
        reduce_cols=embedding_cols,
        skip_cols=skip_cols,
        method=method,
        scale=scale,
        random_state=random_state,
        assign_class=assign_class,
        assign_class_col=assign_class_col,
        assign_class_kwargs=assign_class_kwargs,
        **reduce_kwargs,
    )