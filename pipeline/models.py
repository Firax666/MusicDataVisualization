# pipeline/models.py
"""
Data models for a single row of the final visualisation CSV.

Public API
----------
SongRow                   -- dataclass representing one row
song_row_from_dict(dto)   -- build SongRow from a dict / pd.Series / mapping
load_song_rows(csv_path)  -- read the resulting CSV -> List[SongRow]
song_rows_from_dataframe  -- same, from an in-memory DataFrame

Filter helpers
--------------
filter_by_genre, filter_by_decade, filter_by_class,
with_av_only, class_counts

Provenance
----------
Each row also carries the pipeline methods that produced it:

* ``reduction_method``         -- e.g. ``"tsne"``, ``"pca"``, ``"umap"``
* ``class_assignment_method``  -- e.g. ``"kmeans"``, ``"quadrant"``,
                                   ``"quadrant_median"``, ``"dbscan"``,
                                   ``"none"`` or ``None`` when disabled

These columns are added by ``reduction.reduce_to_2d`` and read back
verbatim here.  ``auto_class`` (the label itself) remains parametrisable
via the ``class_col`` argument on the loaders.
"""
from __future__ import annotations

import csv
import math
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, List, Optional

try:
    import pandas as pd
except ImportError:  # pragma: no cover
    pd = None

# cleanup.py joins moods / subgenres with "; "
SPLIT_DELIM = ";"

# Defaults matching classify.py / reduction.py
DEFAULT_CLASS_COL = "auto_class"
REDUCTION_METHOD_COL = "reduction_method"
CLASS_METHOD_COL = "class_assignment_method"


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------
def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    try:
        if pd is not None and pd.isna(value):
            return True
    except (ValueError, TypeError):
        pass
    if isinstance(value, float) and math.isnan(value):
        return True
    if isinstance(value, str) and not value.strip():
        return True
    return False


def _as_str(value: Any) -> Optional[str]:
    return None if _is_missing(value) else str(value).strip()


def _as_float(value: Any) -> Optional[float]:
    if _is_missing(value):
        return None
    try:
        f = float(value)
    except (ValueError, TypeError):
        return None
    return None if math.isnan(f) else f


def _as_int(value: Any) -> Optional[int]:
    if _is_missing(value):
        return None
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return None


def _as_list(value: Any, delim: str = SPLIT_DELIM) -> List[str]:
    if _is_missing(value):
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if not _is_missing(v)]
    return [p.strip() for p in str(value).split(delim) if p.strip()]


# ---------------------------------------------------------------------------
# Row model
# ---------------------------------------------------------------------------
@dataclass
class SongRow:
    # --- 2D coordinates (from reduction) ---
    dim_1: float
    dim_2: float

    # --- identity ---
    song: str
    quadrant: Optional[str]
    artist: Optional[str]
    title: Optional[str]

    # --- cleaned metadata ---
    release_year: Optional[int]
    release_decade: Optional[str]
    duration: Optional[float]                       # seconds
    moods: List[str] = field(default_factory=list)
    main_genre: Optional[str] = None
    subgenres: List[str] = field(default_factory=list)

    # --- audio-derived affect ---
    arousal: Optional[float] = None
    valence: Optional[float] = None

    # --- auto-assigned class (from classify.py) ---
    auto_class: Optional[str] = None

    # --- provenance: which pipeline methods produced this row ---
    reduction_method: Optional[str] = None
    class_assignment_method: Optional[str] = None

    # ------------------------------------------------------------------
    # Convenience
    # ------------------------------------------------------------------
    @property
    def has_av(self) -> bool:
        return self.arousal is not None and self.valence is not None

    @property
    def has_class(self) -> bool:
        return self.auto_class is not None and self.auto_class != ""

    @property
    def is_complete(self) -> bool:
        """All fields needed for visualisation are present."""
        return (
            self.artist is not None
            and self.title is not None
            and self.main_genre is not None
            and self.has_av
        )

    def hover_label(self) -> str:
        parts = [self.song]
        if self.artist and self.title:
            parts.append(f"{self.artist} \u2014 {self.title}")
        elif self.title:
            parts.append(self.title)
        if self.quadrant:
            parts.append(f"[{self.quadrant}]")
        if self.auto_class:
            parts.append(f"{{{self.auto_class}}}")
        return " | ".join(parts)

    def provenance(self) -> str:
        """Short human-readable summary, e.g. 'tsne + kmeans'."""
        red = self.reduction_method or "?"
        cls = self.class_assignment_method
        return f"{red} + {cls}" if cls else f"{red} (no classifier)"

    def to_dict(self, class_col: str = DEFAULT_CLASS_COL) -> dict:
        """
        Inverse of `song_row_from_dict` (round-trippable to CSV).
        Optional columns (`auto_class`, `reduction_method`,
        `class_assignment_method`) are only emitted when set, so
        legacy round-trips stay byte-identical.
        """
        d = {
            "dim_1": self.dim_1,
            "dim_2": self.dim_2,
            "Song": self.song,
            "Quadrant": self.quadrant,
            "Artist": self.artist,
            "Title": self.title,
            "release_year": self.release_year,
            "release_decade": self.release_decade,
            "duration": self.duration,
            "moods": SPLIT_DELIM.join(self.moods),
            "main_genre": self.main_genre,
            "subgenres": SPLIT_DELIM.join(self.subgenres),
            "Arousal": self.arousal,
            "Valence": self.valence,
        }
        if self.auto_class is not None:
            d[class_col] = self.auto_class
        if self.reduction_method is not None:
            d[REDUCTION_METHOD_COL] = self.reduction_method
        if self.class_assignment_method is not None:
            d[CLASS_METHOD_COL] = self.class_assignment_method
        return d


# ---------------------------------------------------------------------------
# Key aliases: allow legacy CSV columns too ("Year" / "Genres" etc.)
# ---------------------------------------------------------------------------
_KEY_ALIASES = {
    "dim_1":          ("dim_1",),
    "dim_2":          ("dim_2",),
    "song":           ("Song", "song"),
    "quadrant":       ("Quadrant", "quadrant"),
    "artist":         ("Artist", "artist"),
    "title":          ("Title", "title"),
    "release_year":   ("release_year",),
    "release_decade": ("release_decade",),
    "duration":       ("duration", "Duration"),
    "moods":          ("moods",),
    "main_genre":     ("main_genre",),
    "subgenres":      ("subgenres",),
    "arousal":        ("Arousal", "arousal"),
    "valence":        ("Valence", "valence"),
}


def _pick(dto: Any, key: str) -> Any:
    """Fetch `key` (with aliases) from a dict-like or pandas.Series."""
    for alias in _KEY_ALIASES[key]:
        try:
            if alias in dto:
                return dto[alias]
        except TypeError:
            continue
    return None


def _pick_raw(dto: Any, name: str) -> Any:
    """Fetch `name` verbatim from a dict-like or pandas.Series."""
    try:
        if name in dto:
            return dto[name]
    except TypeError:
        pass
    return None


# ---------------------------------------------------------------------------
# DTO -> object
# ---------------------------------------------------------------------------
def song_row_from_dict(dto: Any, class_col: str = DEFAULT_CLASS_COL) -> SongRow:
    """
    Build a `SongRow` from a single row.

    `dto` may be:
      * a plain dict (e.g. csv.DictReader row)
      * a pandas.Series (e.g. `df.iloc[i]`)
      * any mapping exposing __contains__ / __getitem__

    `class_col` matches whatever `assign_class_col` was used during
    reduction (see classify.py).  Missing or empty values become
    `None`; provenance columns are also looked up verbatim.

    Raises
    ------
    ValueError
        If `dim_1`/`dim_2` or `Song` are missing (a hard requirement
        for visualisation).
    """
    dim_1 = _as_float(_pick(dto, "dim_1"))
    dim_2 = _as_float(_pick(dto, "dim_2"))
    if dim_1 is None or dim_2 is None:
        raise ValueError(
            f"Row is missing dim_1/dim_2: "
            f"{dto if isinstance(dto, dict) else type(dto).__name__}"
        )

    song = _as_str(_pick(dto, "song"))
    if song is None:
        raise ValueError("Row is missing the Song identifier")

    return SongRow(
        dim_1=dim_1,
        dim_2=dim_2,
        song=song,
        quadrant=_as_str(_pick(dto, "quadrant")),
        artist=_as_str(_pick(dto, "artist")),
        title=_as_str(_pick(dto, "title")),
        release_year=_as_int(_pick(dto, "release_year")),
        release_decade=_as_str(_pick(dto, "release_decade")),
        duration=_as_float(_pick(dto, "duration")),
        moods=_as_list(_pick(dto, "moods")),
        main_genre=_as_str(_pick(dto, "main_genre")),
        subgenres=_as_list(_pick(dto, "subgenres")),
        arousal=_as_float(_pick(dto, "arousal")),
        valence=_as_float(_pick(dto, "valence")),
        auto_class=_as_str(_pick_raw(dto, class_col)),
        reduction_method=_as_str(_pick_raw(dto, REDUCTION_METHOD_COL)),
        class_assignment_method=_as_str(_pick_raw(dto, CLASS_METHOD_COL)),
    )


# ---------------------------------------------------------------------------
# CSV / DataFrame -> List[SongRow]
# ---------------------------------------------------------------------------
def load_song_rows(
    csv_path: str | Path,
    class_col: str = DEFAULT_CLASS_COL,
) -> List[SongRow]:
    """
    Read a merge_tsne-style CSV and return a list of `SongRow` objects.

    Uses pandas if available (faster, handles quoted fields), otherwise
    falls back to the stdlib `csv` module.  Rows that cannot be parsed
    (missing dim_1/dim_2/Song) are skipped with a warning.

    `class_col` is the name of the auto-assigned class column
    (default `"auto_class"`).  Provenance columns (`reduction_method`,
    `class_assignment_method`) are looked up by their fixed names.
    """
    csv_path = Path(csv_path)
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV not found: {csv_path}")

    rows: List[SongRow] = []
    skipped = 0

    if pd is not None:
        df = pd.read_csv(csv_path)
        if class_col not in df.columns:
            print(f"[models] note: no '{class_col}' column in {csv_path}")
        for dto in df.to_dict(orient="records"):
            try:
                rows.append(song_row_from_dict(dto, class_col=class_col))
            except ValueError:
                skipped += 1
    else:
        with open(csv_path, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            if reader.fieldnames and class_col not in reader.fieldnames:
                print(f"[models] note: no '{class_col}' column in {csv_path}")
            for dto in reader:
                try:
                    rows.append(song_row_from_dict(dto, class_col=class_col))
                except ValueError:
                    skipped += 1

    if skipped:
        print(f"[models] skipped {skipped} malformed row(s) in {csv_path}")
    return rows


def song_rows_from_dataframe(
    df: "pd.DataFrame",
    class_col: str = DEFAULT_CLASS_COL,
) -> List[SongRow]:
    """Same as `load_song_rows` but from an in-memory DataFrame."""
    if pd is None:
        raise ImportError("pandas is required for song_rows_from_dataframe")
    return [
        song_row_from_dict(dto, class_col=class_col)
        for dto in df.to_dict(orient="records")
    ]


# ---------------------------------------------------------------------------
# Filter helpers (handy for chart code)
# ---------------------------------------------------------------------------
def filter_by_genre(rows: Iterable[SongRow], genre: str) -> List[SongRow]:
    return [r for r in rows if r.main_genre == genre]


def filter_by_decade(rows: Iterable[SongRow], decade: str) -> List[SongRow]:
    return [r for r in rows if r.release_decade == decade]


def filter_by_class(rows: Iterable[SongRow], label: str) -> List[SongRow]:
    return [r for r in rows if r.auto_class == label]


def filter_by_reduction_method(rows: Iterable[SongRow], method: str) -> List[SongRow]:
    return [r for r in rows if r.reduction_method == method]


def filter_by_classifier(rows: Iterable[SongRow], method: str) -> List[SongRow]:
    return [r for r in rows if r.class_assignment_method == method]


def with_av_only(rows: Iterable[SongRow]) -> List[SongRow]:
    return [r for r in rows if r.has_av]


def class_counts(rows: Iterable[SongRow]) -> dict[str, int]:
    """Count auto-assigned classes across `rows` (skipping None/empty)."""
    return dict(Counter(r.auto_class for r in rows if r.has_class))


def provenance_summary(rows: Iterable[SongRow]) -> dict[str, int]:
    """Count rows by (reduction_method, class_assignment_method)."""
    return dict(Counter(r.provenance() for r in rows))


# ---------------------------------------------------------------------------
# Manual smoke-test:  `python -m pipeline.models merge_tsne_cleaned.csv`
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import sys

    path = sys.argv[1] if len(sys.argv) > 1 else "merge_tsne_cleaned.csv"
    class_col = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_CLASS_COL

    songs = load_song_rows(path, class_col=class_col)
    print(f"Loaded {len(songs)} rows from {path} (class_col='{class_col}')")

    if songs:
        r = songs[0]
        print("\nFirst row:")
        print(f"  id          : {r.song}")
        print(f"  artist/title: {r.artist} \u2014 {r.title}")
        print(f"  decade      : {r.release_decade}")
        print(f"  main_genre  : {r.main_genre}")
        print(f"  moods       : {r.moods[:3]}{'...' if len(r.moods) > 3 else ''}")
        print(f"  subgenres   : {r.subgenres[:3]}{'...' if len(r.subgenres) > 3 else ''}")
        print(f"  A / V       : {r.arousal} / {r.valence}")
        print(f"  auto_class  : {r.auto_class}")
        print(f"  reduction   : {r.reduction_method}")
        print(f"  classifier  : {r.class_assignment_method}")
        print(f"  provenance  : {r.provenance()}")
        print(f"  coords      : ({r.dim_1:.2f}, {r.dim_2:.2f})")
        print(f"  hover label : {r.hover_label()}")

    n_complete = sum(1 for s in songs if s.is_complete)
    n_av       = sum(1 for s in songs if s.has_av)
    n_classed  = sum(1 for s in songs if s.has_class)
    print(f"\nComplete: {n_complete}/{len(songs)}  A/V: {n_av}/{len(songs)}  "
          f"classed: {n_classed}/{len(songs)}")

    if n_classed:
        counts = class_counts(songs)
        print("class distribution:")
        for label, n in sorted(counts.items(), key=lambda x: -x[1]):
            print(f"  {label:12s} {n}")

    prov = provenance_summary(songs)
    if prov:
        print("provenance:")
        for p, n in sorted(prov.items(), key=lambda x: -x[1]):
            print(f"  {p:30s} {n}")