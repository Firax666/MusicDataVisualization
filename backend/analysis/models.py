from django.db import models
import uuid
from pathlib import Path
from django.utils import timezone

# Create UUID.ext for uploaded files

def upload_song_path(instance, filename):
    ext = Path(filename).suffix.lower()
    return f"recordings/{timezone.now():%Y/%m}/{upload_song_path()}/{uuid.uuid4().hex}{ext}" # by default uses MEDIA_ROOT from settings

# Create your models here.
class Song(models.Model):
    name = models.CharField(max_length=100)
    path = models.FileField(upload_to=upload_song_path) 
    label = models.CharField(max_length=100)
    confidence = models.FloatField()
    scores = models.JSONField()