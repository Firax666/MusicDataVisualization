from django.db import models
from django.contrib.postgres.fields import ArrayField
import uuid
from pathlib import Path
from django.utils import timezone

# Create UUID.ext for uploaded files

def upload_song_path(instance, filename):
    ext = Path(filename).suffix.lower()
    return f"recordings/{timezone.now():%Y/%m}/{uuid.uuid4().hex}{ext}" # by default uses MEDIA_ROOT from settings

# Create your models here.
class Song(models.Model):
    name = models.CharField(max_length=100)
    path = models.FileField(upload_to=upload_song_path) 
    label = models.CharField(max_length=100,null=True)
    confidence = models.FloatField(null=True)
    scores = models.JSONField(null=True)


class SongTSNE(models.Model):
    song = models.CharField(max_length=20, unique=True)  # e.g. "A001"
    artist = models.CharField(max_length=255)
    title = models.CharField(max_length=255)

    quadrant = models.CharField(max_length=2)  # Q1-Q4
    arousal = models.FloatField()
    valence = models.FloatField()

    release_year = models.PositiveSmallIntegerField(null=True, blank=True)
    release_decade = models.CharField(max_length=10, blank=True)  # e.g. "1960s"
    duration = models.PositiveIntegerField(null=True, blank=True)  # seconds

    main_genre = models.CharField(max_length=100, blank=True)
    subgenres = ArrayField(models.CharField(max_length=100), default=list, blank=True)
    moods = ArrayField(models.CharField(max_length=100), default=list, blank=True)

    dim_1 = models.FloatField()
    dim_2 = models.FloatField()
    reduction_method = models.CharField(max_length=20)  # e.g. "tsne"

    auto_class = models.CharField(max_length=10, blank=True)  # e.g. "C6"
    class_assignment_method = models.CharField(max_length=20, blank=True)  # e.g. "gmm"

    class Meta:
        indexes = [
            models.Index(fields=["quadrant"]),
            models.Index(fields=["main_genre"]),
            models.Index(fields=["release_decade"]),
        ]

    def __str__(self):
        return f"{self.artist} - {self.title}"