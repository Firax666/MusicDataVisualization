import pandas as pd
from django.core.management.base import BaseCommand

from analysis.models import SongTSNE


def split_list(value):
    if pd.isna(value):
        return []
    return [v.strip() for v in value.split(";") if v.strip()]


class Command(BaseCommand):
    help = "Load tracks from a CSV file"

    def add_arguments(self, parser):
        parser.add_argument("csv_path")

    def handle(self, *args, **options):
        df = pd.read_csv(options["csv_path"])

        tracks = [
            SongTSNE(
                song=row.Song,
                artist=row.Artist,
                title=row.Title,
                quadrant=row.Quadrant,
                arousal=row.Arousal,
                valence=row.Valence,
                release_year=None if pd.isna(row.release_year) else int(row.release_year),
                release_decade=row.release_decade if pd.notna(row.release_decade) else "",
                duration=None if pd.isna(row.duration) else int(row.duration),
                main_genre=row.main_genre if pd.notna(row.main_genre) else "",
                subgenres=split_list(row.subgenres),
                moods=split_list(row.moods),
                dim_1=row.dim_1,
                dim_2=row.dim_2,
                reduction_method=row.reduction_method,
                auto_class=row.auto_class if pd.notna(row.auto_class) else "",
                class_assignment_method=(
                    row.class_assignment_method if pd.notna(row.class_assignment_method) else ""
                ),
            )
            for row in df.itertuples(index=False)
        ]

        SongTSNE.objects.bulk_create(tracks, batch_size=500, ignore_conflicts=True)
        self.stdout.write(self.style.SUCCESS(f"Processed {len(tracks)} rows"))