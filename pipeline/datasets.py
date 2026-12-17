import os
import pandas as pd

from base import DatasetProvider
# append to pipeline/datasets.py
from cleanup import apply_cleanup

class CsvAudioDataset(DatasetProvider):
    """Any CSV that already has an 'audio_path' column."""

    def __init__(self, csv_path, metadata_columns=None, skip_columns=None):
        self.csv_path = csv_path
        self._meta = metadata_columns
        self._skip = list(skip_columns or [])

    def load(self):
        return pd.read_csv(self.csv_path)

    @property
    def metadata_columns(self):
        if self._meta is not None:
            return list(self._meta)
        cols = pd.read_csv(self.csv_path, nrows=0).columns.tolist()
        return [c for c in cols if c != "audio_path"]

    @property
    def skip_columns(self):
        return self._skip


class MergeDataset(DatasetProvider):
    """MERGE (Zenodo 13939205): metadata CSV, optional av_values CSV, audio files."""

    def __init__(
        self,
        metadata_csv,
        audio_dir,
        av_values_csv=None,
        audio_filename="{Song}.wav",
        metadata_columns=None,
        skip_columns=None,
    ):
        self.metadata_csv = metadata_csv
        self.audio_dir = audio_dir
        self.av_values_csv = av_values_csv
        self.audio_filename = audio_filename
        self._meta = metadata_columns
        self._skip = list(skip_columns or [])

    def _all_columns(self):
        cols = pd.read_csv(self.metadata_csv, nrows=0).columns.tolist()
        if self.av_values_csv:
            av_cols = pd.read_csv(self.av_values_csv, nrows=0).columns.tolist()
            cols += [c for c in av_cols if c not in cols]
        return cols

    @property
    def metadata_columns(self):
        cols = self._meta if self._meta is not None else self._all_columns()
        return [c for c in cols if c != "audio_path"]

    @property
    def skip_columns(self):
        return [c for c in self._skip if c != "audio_path"]

    def load(self):
        df = pd.read_csv(self.metadata_csv).copy()
        if self.av_values_csv:
            av = pd.read_csv(self.av_values_csv)
            df = df.merge(av, on="Song", how="left")

        def _path(row):
            return os.path.join(
                self.audio_dir,
                self.audio_filename.format(
                    Song=str(row["Song"]),
                    Quadrant=str(row.get("Quadrant", "")),
                ),
            )

        df["audio_path"] = df.apply(_path, axis=1)

        missing = df.loc[
            ~df["audio_path"].map(os.path.exists), "audio_path"
        ].tolist()
        if missing:
            raise FileNotFoundError(
                f"{len(missing)} audio files missing under '{self.audio_dir}' "
                f"(first: {missing[:3]})."
            )
        return df

class CleanedMergeDataset(MergeDataset):
    """MergeDataset + cleanup (reduced moods, main/sub genres, year, decade)."""

    def __init__(self, *args, top_moods: int = 5, **kwargs):
        super().__init__(*args, **kwargs)
        self.top_moods = top_moods

    def load(self):
        df = super().load()                       # AV merged, audio_path added
        return apply_cleanup(df, top_moods=self.top_moods)