import os
import pandas as pd
from .base import DatasetProvider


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
    def __init__(
        self,
        metadata_csv,
        audio_dir,
        audio_filename="{Song}.wav",
        metadata_columns=None,
        skip_columns=None,
    ):
        self.metadata_csv = metadata_csv
        self.audio_dir = audio_dir
        self.audio_filename = audio_filename
        self._meta = metadata_columns
        self._skip = list(skip_columns or [])

    def load(self):
        df = pd.read_csv(self.metadata_csv).copy()
        df["audio_path"] = df["Song"].astype(str).apply(
            lambda s: os.path.join(
                self.audio_dir, self.audio_filename.format(Song=s)
            )
        )
        return df

    @property
    def metadata_columns(self):
        if self._meta is not None:
            return list(self._meta)
        cols = pd.read_csv(self.metadata_csv, nrows=0).columns.tolist()
        return cols

    @property
    def skip_columns(self):
        return self._skip