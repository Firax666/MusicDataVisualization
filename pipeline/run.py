from datasets import CleanedMergeDataset
from encoders import MertEncoder
from runner import run_pipeline

dataset = CleanedMergeDataset(
    metadata_csv="./data/merge/merge_audio/MERGE_Audio_Balanced/merge_audio_balanced_metadata.csv",
    audio_dir="./data/merge/merge_audio/MERGE_Audio_Balanced",
    av_values_csv="./data/merge/merge_audio/MERGE_Audio_Balanced/merge_audio_balanced_av_values.csv",
    audio_filename="{Quadrant}/{Song}.mp3",
    metadata_columns=[
        "Song", "Quadrant", "Artist", "Title",
        "release_year", "release_decade", "duration",
        "moods", "main_genre", "subgenres",
        "Arousal", "Valence",
    ],
    skip_columns=[
        "AllMusic Id", "AllMusic Extraction Date", "Moods", "MoodsAll",
        "MoodsAllWeights", "GenreWeights", "Themes", "ThemeWeights",
        "Styles", "StyleWeights", "AppearancesTrackIDs",
        "AppearancesAlbumIDs", "Sample", "SampleURL",
        "Year", "ActualYear", "Genres", "Duration",
    ],
    top_moods=5,
)

encoder = MertEncoder()

result = run_pipeline(
    dataset,
    encoder,
    method="tsne",
    cache_dir="./cache",
    limit=200,
    assign_class="kmeans",
    assign_class_col="auto_class",
    assign_class_kwargs={"n_clusters": 6},
)
result.to_csv("merge_tsne_cleaned.csv", index=False)