from rest_framework import serializers

from .models import Song, SongTSNE

class SongSerializer(serializers.ModelSerializer):
    class Meta:
        model = Song
        fields = '__all__'
        read_only_fields = ["id","label","confidence","scores"]
        
class SongTSNESerializer(serializers.ModelSerializer):
    class Meta:
        model = SongTSNE
        fields = [
            # "id",
            # "song",
            # "artist",
            "title",
            "quadrant",
            # "arousal",
            # "valence",
            # "release_year",
            # "release_decade",
            # "duration",
            "main_genre",
            # "subgenres",
            # "moods",
            "dim_1",
            "dim_2",
            # "reduction_method",
            "auto_class",
            # "class_assignment_method",
        ]
        read_only_fields = fields