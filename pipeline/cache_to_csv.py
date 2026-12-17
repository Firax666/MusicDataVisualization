import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from datasets import CleanedMergeDataset, MergeDataset
from reduction import reduce_to_2d


MERGE_METADATA = "./data/merge/merge_audio/MERGE_Audio_Balanced/merge_audio_balanced_metadata.csv"
MERGE_AUDIO_DIR = "./data/merge/merge_audio/MERGE_Audio_Balanced"
MERGE_AV = "./data/merge/merge_audio/MERGE_Audio_Balanced/merge_audio_balanced_av_values.csv"

METADATA_COLUMNS = [
    "Song", "Quadrant", "Artist", "Title",
    "release_year", "release_decade", "duration",
    "moods", "main_genre", "subgenres",
    "Arousal", "Valence",
]
SKIP_COLUMNS = [
    "AllMusic Id", "AllMusic Extraction Date", "Moods", "MoodsAll",
    "MoodsAllWeights", "GenreWeights", "Themes", "ThemeWeights",
    "Styles", "StyleWeights", "AppearancesTrackIDs",
    "AppearancesAlbumIDs", "Sample", "SampleURL",
    "Year", "ActualYear", "Genres", "Duration",
]


def cache_to_csv(
    cache_path="./cache/mert.npz",
    out_path="merge_tsne.csv",
    method="tsne",
    scale=True,
    random_state=42,
    limit=None,
    prefix="mert",
    assign_class=None,
    assign_class_col="auto_class",
    assign_class_kwargs=None,
    **method_kwargs,
):
    cache_path = Path(cache_path)
    if not cache_path.exists():
        raise FileNotFoundError(
            f"No cache at {cache_path}. Run run.py first to populate it."
        )

    embeddings = np.load(cache_path)["embeddings"]
    n_cached, dim = embeddings.shape
    print(f"[cache] {n_cached} embeddings x {dim} dims from {cache_path}")

    n = n_cached if limit is None else min(limit, n_cached)
    if n < n_cached:
        print(f"[cache] using first {n} rows (limit={limit})")
    embeddings = embeddings[:n]

    dataset = CleanedMergeDataset(
        metadata_csv=MERGE_METADATA,
        audio_dir=MERGE_AUDIO_DIR,
        av_values_csv=MERGE_AV,
        audio_filename="{Quadrant}/{Song}.mp3",
        metadata_columns=METADATA_COLUMNS,
        skip_columns=SKIP_COLUMNS,
        top_moods=5,
    )
    df = dataset.load().iloc[:n].reset_index(drop=True)

    if len(df) != n:
        raise ValueError(
            f"Dataset produced {len(df)} rows but cache has {n}. "
            f"Cache was built from a different dataset slice."
        )

    emb_cols = [f"{prefix}_{i}" for i in range(dim)]
    emb_df = pd.DataFrame(embeddings, columns=emb_cols, index=df.index)
    table = pd.concat([df, emb_df], axis=1)

    skip_cols = [c for c in dataset.skip_columns if c in table.columns]

    print(f"[reduce] method={method} scale={scale} on {n} x {dim}")
    result = reduce_to_2d(
        table,
        metadata_cols=dataset.metadata_columns,
        reduce_cols=emb_cols,
        skip_cols=skip_cols,
        method=method,
        scale=scale,
        random_state=random_state,
        **method_kwargs,
    )
    result.to_csv(out_path, index=False)
    print(f"[done] wrote {out_path} ({len(result)} rows, {len(result.columns)} cols)")
    return result


if __name__ == "__main__":
    import json
    from classify import AVAILABLE_METHODS

    p = argparse.ArgumentParser()
    p.add_argument("--cache", default="./cache/mert.npz")
    p.add_argument("--out", default="merge_tsne.csv")
    p.add_argument("--method", default="tsne", choices=["pca", "tsne", "umap"])
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--no-scale", action="store_true")
    p.add_argument("--perplexity", type=float, default=None)

    # --- auto class assignment ---
    p.add_argument("--assign-class", default=None,
                   choices=["none"] + AVAILABLE_METHODS,
                   help="auto-assign a class per row during reduction")
    p.add_argument("--assign-class-col", default="auto_class")
    p.add_argument("--n-clusters", type=int, default=None,
                   help="shorthand for clustering methods")
    p.add_argument("--assign-class-kwargs", default=None,
                   help="extra kwargs as a JSON object")
    args = p.parse_args()

    kw = {}
    if args.perplexity is not None:
        kw["perplexity"] = args.perplexity

    ack = {}
    if args.assign_class_kwargs:
        ack.update(json.loads(args.assign_class_kwargs))
    if args.n_clusters is not None:
        ack["n_clusters"] = args.n_clusters

    cache_to_csv(
        cache_path=args.cache,
        out_path=args.out,
        method=args.method,
        scale=not args.no_scale,
        limit=args.limit,
        assign_class=args.assign_class,
        assign_class_col=args.assign_class_col,
        assign_class_kwargs=ack or None,
        **kw,
    )