from datasets import MergeDataset
from encoders import MertEncoder
from runner import run_pipeline

dataset = MergeDataset(
    metadata_csv="./data/merge/merge_audio/metadata.csv",
    audio_dir="./data/merge/merge_audio/audio",
    metadata_columns=["Song", "Quadrant", "Genres"],
    skip_columns=["SampleURL", "AppearancesTrackIDs"],
)

encoder = MertEncoder(model_id="m-a-p/MERT-v1-330M")

result = run_pipeline( 
    dataset,
    encoder,
    method="tsne",
    cache_dir="./cache",
)
result.to_csv("merge_tsne.csv", index=False)