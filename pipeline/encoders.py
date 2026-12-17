import numpy as np
import soundfile as sf
import torch
import torchaudio
from transformers import Wav2Vec2FeatureExtractor, AutoModel

from base import AudioEncoder


class MertEncoder(AudioEncoder):
    def __init__(
        self,
        model_id="m-a-p/MERT-v1-330M",
        device=None,
        layer=None,
    ):
        self.model_id = model_id
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.layer = layer
        self._model = None
        self._processor = None

    @property
    def name(self):
        return "mert"

    def load(self):
        if self._model is not None:
            return
        self._processor = Wav2Vec2FeatureExtractor.from_pretrained(
            self.model_id, trust_remote_code=True
        )
        self._model = AutoModel.from_pretrained(
            self.model_id, trust_remote_code=True
        ).to(self.device).eval()
        if hasattr(self._model.config, "output_hidden_states"):
            self._model.config.output_hidden_states = True

    def encode(self, audio_path):
        self.load()
        audio = self._read_audio(audio_path)
        inputs = self._processor(
            audio,
            sampling_rate=self._processor.sampling_rate,
            return_tensors="pt",
        )
        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        with torch.no_grad():
            out = self._model(**inputs, output_hidden_states=True)

        hidden_states = getattr(out, "hidden_states", None)

        if hidden_states is None and hasattr(self._model, "wav2vec2"):
            with torch.no_grad():
                inner = self._model.wav2vec2(
                    **inputs, output_hidden_states=True, return_dict=True
                )
            hidden_states = getattr(inner, "hidden_states", None)

        if hidden_states is not None:
            hidden = torch.stack(hidden_states).squeeze(1)  # (L, T, D)
        else:
            last = getattr(out, "last_hidden_state", None)
            if last is None:
                raise RuntimeError(
                    f"Unable to get hidden_states from MERT. "
                    f"Output type: {type(out)}; "
                    f"keys: {list(out.keys()) if hasattr(out, 'keys') else 'n/a'}"
                )
            print("[mert] hidden_states unavailable; using last layer only")
            hidden = last  # (1, T, D)
            self.layer = None

        if self.layer is not None:
            hidden = hidden[self.layer:self.layer + 1]

        return hidden.mean(dim=(0, 1)).cpu().numpy()

    def _read_audio(self, path):
        data, sr = sf.read(path, always_2d=True)
        wav = torch.from_numpy(data.T).float()

        if wav.shape[0] > 1:
            wav = wav.mean(dim=0, keepdim=True)

        if sr != self._processor.sampling_rate:
            wav = torchaudio.functional.resample(
                wav, sr, self._processor.sampling_rate
            )

        return wav.squeeze(0).numpy()