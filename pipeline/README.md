# Music Data Visualization Pipeline

A Python pipeline for extracting audio embeddings from the MERGE Audio Balanced dataset and reducing them to two dimensions for visualization.

The pipeline uses **MERT** (`m-a-p/MERT-v1-330M`) to encode audio and supports **PCA**, **t-SNE**, and **UMAP** for dimensionality reduction. It also supports optional **auto class assignment** (clustering or rule-based) and a **row model** for loading the result CSV.

## Quick start

### 1. Install dependencies

From the repository root:

    pip install -r requirements.txt

For UMAP support:

    pip install umap-learn

### 2. Prepare the dataset

Download and extract MERGE Audio Balanced:

    python pipeline/download.py

The pipeline expects the following dataset structure:

    data/
    └── merge/
        └── merge_audio/
            └── MERGE_Audio_Balanced/
                ├── merge_audio_balanced_metadata.csv
                ├── merge_audio_balanced_av_values.csv
                ├── Q1/
                ├── Q2/
                ├── Q3/
                └── Q4/

If your dataset is stored elsewhere, update the paths in `pipeline/run.py`.

### 3. Run the pipeline

    python pipeline/run.py

The default configuration:
- Loads the cleaned MERGE dataset.
- Extracts audio embeddings using MERT.
- Uses t-SNE for dimensionality reduction.
- Processes the first 200 tracks.
- Saves embeddings in `./cache`.
- Exports the result to `merge_tsne_cleaned.csv`.

To process the entire dataset, remove or change `limit=200` in `pipeline/run.py`.

### 4. Visualize the results

    python pipeline/visualize.py --csv merge_tsne_cleaned.csv

Color points by a different metadata column:

    python pipeline/visualize.py --csv merge_tsne_cleaned.csv --color-by Quadrant

Save the visualization as an image:

    python pipeline/visualize.py \
      --csv merge_tsne_cleaned.csv \
      --color-by Arousal \
      --out visualization.png

## Pipeline overview

1. **Dataset loading** – Loads metadata and locates corresponding audio files.
2. **Metadata cleaning** – Processes release dates, duration, moods, and genres.
3. **Audio encoding** – Converts audio tracks into MERT embeddings.
4. **Caching** – Saves embeddings to allow interrupted runs to resume.
5. **Dimensionality reduction** – Projects embeddings into two dimensions.
6. **Class assignment** *(optional)* – Auto-labels rows via clustering or rules.
7. **Export** – Saves coordinates, metadata, and provenance to a CSV file.
8. **Visualization** – Displays an interactive scatter plot.

## Project structure

    pipeline/
    ├── README.md
    ├── base.py             # Dataset and encoder interfaces
    ├── cache_to_csv.py     # Generate CSV from cached embeddings
    ├── classify.py         # Auto class assignment methods
    ├── cleanup.py          # Metadata cleaning
    ├── datasets.py         # Dataset providers
    ├── download.py         # Dataset download and extraction
    ├── encoders.py         # MERT audio encoder
    ├── methods.py          # PCA, t-SNE, and UMAP
    ├── models.py           # SongRow dataclass + CSV loader
    ├── preprocess.py       # Feature preprocessing
    ├── reduction.py        # Dimensionality reduction + class assignment
    ├── run.py              # Pipeline configuration
    ├── runner.py           # Pipeline execution and caching
    └── visualize.py        # Scatter plot visualization

## Configuration

The example in `run.py` uses:

| Parameter | Default |
|---|---|
| Dataset | MERGE Audio Balanced |
| Encoder | MERT (`m-a-p/MERT-v1-330M`) |
| Reduction method | t-SNE |
| Cache directory | `./cache` |
| Processing limit | 200 tracks |
| Output | `merge_tsne_cleaned.csv` |

The dataset configuration expects:

- Metadata: `merge_audio_balanced_metadata.csv`
- Arousal/valence data: `merge_audio_balanced_av_values.csv`
- Audio files: `{Quadrant}/{Song}.mp3`

Update the dataset paths and filename template if your local directory structure differs.

## Embedding cache

Embeddings are stored in:

    cache/mert.npz

The pipeline saves checkpoints every 20 tracks by default. When restarted, it can reuse completed embeddings instead of processing those tracks again.

**Note:** The cache depends on dataset row order. If the dataset, its ordering, or the encoder changes, delete the old cache before running the pipeline again.

To generate a new CSV from an existing cache without re-encoding audio:

    python pipeline/cache_to_csv.py --cache ./cache/mert.npz --out merge_tsne.csv

Supported options:

| Argument | Description |
|---|---|
| `--cache` | Embedding cache path |
| `--out` | Output CSV path |
| `--method` | `pca`, `tsne`, or `umap` |
| `--limit` | Maximum number of rows |
| `--no-scale` | Disable feature scaling |
| `--perplexity` | t-SNE perplexity |
| `--assign-class` | Auto class method (see below) |
| `--assign-class-col` | Output column name (default `auto_class`) |
| `--n-clusters` | Shorthand for clustering methods |
| `--assign-class-kwargs` | Extra kwargs as JSON object |

## Auto class assignment

Class labels are computed **once**, at the end of `reduce_to_2d`, on all rows at once (clustering and reduction are global operations).

Available methods (`--assign-class`):

| Method | Description | Input |
|---|---|---|
| `kmeans` | K-means clustering | embeddings |
| `gmm` | Gaussian mixture | embeddings |
| `dbscan` | DBSCAN (`-1` → `noise`) | embeddings |
| `agglomerative` | Ward hierarchical | embeddings |
| `spectral` | Spectral clustering | embeddings |
| `quadrant` | Q1–Q4 from Arousal/Valence thresholds | metadata |
| `quadrant_median` | Same, split at medians | metadata |
| `quantile` | Quantile bins of Arousal/Valence | metadata |
| `none` | Disable (no column added) | — |

Examples:

    # K-means with 6 clusters
    python pipeline/cache_to_csv.py \
      --cache ./cache/mert.npz \
      --out merge_tsne_cleaned.csv \
      --assign-class kmeans --n-clusters 6

    # Quadrant labels derived from Arousal/Valence
    python pipeline/cache_to_csv.py --assign-class quadrant

Clustering methods also accept `use_coords=true` (via `--assign-class-kwargs '{"use_coords": true}'`) to cluster the 2-D t-SNE coordinates instead of the high-dim embeddings.

## Output

The generated CSV contains two-dimensional coordinates, metadata, and provenance. Example columns:

| Column | Description |
|---|---|
| `dim_1`, `dim_2` | Reduced embedding coordinates |
| `Song` | Song identifier |
| `Artist` | Artist name |
| `Title` | Track title |
| `Quadrant` | MERGE quadrant |
| `release_year` | Release year (parsed) |
| `release_decade` | Release decade (`1970s`, …) |
| `duration` | Track duration (seconds) |
| `moods` | Top-N moods (`"; "`-separated) |
| `main_genre` | Broad main genre |
| `subgenres` | Subgenres + styles (`"; "`-separated) |
| `Arousal` | Arousal value, if available |
| `Valence` | Valence value, if available |
| `auto_class` | Auto-assigned class (when enabled) |
| `reduction_method` | Method used to produce `dim_1`/`dim_2` |
| `class_assignment_method` | Method used to produce `auto_class` |

The exact metadata columns depend on the dataset configuration.

## Reading results as objects

`models.py` provides a `SongRow` dataclass and loaders:

```python
from models import load_song_rows, filter_by_class, class_counts

songs = load_song_rows("merge_tsne_cleaned.csv")

songs[0].artist           # "Louis Armstrong"
songs[0].main_genre       # "Pop/Rock"
songs[0].moods            # ["Poignant", "Gentle", ...]  (list)
songs[0].auto_class       # "C0"  (when class assignment was enabled)
songs[0].provenance()     # "tsne + kmeans"

filter_by_class(songs, "C0")
class_counts(songs)       # {'C0': 34, 'C1': 29, ...}
```

Pass `class_col=<name>` if you used `--assign-class-col <name>`. Legacy CSVs without the new columns still load — provenance/class fields default to `None`.

## Visualization options

`visualize.py` supports:

| Argument | Description |
|---|---|
| `--csv` | Input CSV file |
| `--color-by` | Metadata column used for coloring |
| `--out` | Optional PNG output path |
| `--title` | Plot title |
| `--radius` | Hover-selection radius |
| `--point-size` | Scatter point size |

Numeric columns use a continuous color scale, while categorical columns use a legend. Hovering over points displays available track information.

Useful `--color-by` values: `Quadrant`, `Arousal`, `Valence`, `main_genre`, `release_decade`, `auto_class`.

## Extending the pipeline

The pipeline defines two main interfaces in `base.py`:

- `DatasetProvider` – for implementing custom dataset loaders.
- `AudioEncoder` – for implementing custom audio embedding models.

`CsvAudioDataset` can be used with a CSV containing an `audio_path` column. A custom encoder must implement `load()`, `encode(audio_path)`, and provide a stable `name`.

New class-assignment methods can be added to `classify.py` by registering a callable in `_CLASSIFIERS` (signature `fn(df, embeddings, **kwargs) -> array-like`). Existing methods remain available through `--assign-class` on the CLI.

## Requirements and troubleshooting

The pipeline uses NumPy, pandas, scikit-learn, PyTorch, torchaudio, soundfile, Transformers, Hugging Face Hub, Requests, and Matplotlib.

- **Missing audio files:** Check the dataset directory and `{Quadrant}/{Song}.mp3` filename template.
- **MERT download errors:** Check internet access and the PyTorch/Transformers installation.
- **Slow processing:** Reduce the dataset limit or reuse cached embeddings.
- **Unexpected cache results:** Remove the cache if dataset ordering or encoder configuration changes.
- **UMAP unavailable:** Install it with `pip install umap-learn`.
- **Visualization errors:** Ensure the input CSV contains `dim_1` and `dim_2`.
- **Unknown `--assign-class` method:** Run `python -m pipeline.classify` to list available methods.
- **`auto_class` column missing:** Class assignment is opt-in — pass `--assign-class <method>` when generating the CSV.