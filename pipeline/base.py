from abc import ABC, abstractmethod
import numpy as np
import pandas as pd


class DatasetProvider(ABC):
    @abstractmethod
    def load(self) -> pd.DataFrame: ...

    @property
    @abstractmethod
    def metadata_columns(self) -> list[str]: ...

    @property
    def skip_columns(self) -> list[str]:
        return []


class AudioEncoder(ABC):
    name: str = "encoder"

    @abstractmethod
    def load(self) -> None:
        """Initialize heavy resources (model, processor). Idempotent."""

    @abstractmethod
    def encode(self, audio_path: str) -> np.ndarray: ...

    def encode_batch(self, audio_paths: list[str]) -> np.ndarray:
        return np.stack([self.encode(p) for p in audio_paths])

    def embedding_columns(self, dim: int) -> list[str]:
        return [f"{self.name}_{i}" for i in range(dim)]