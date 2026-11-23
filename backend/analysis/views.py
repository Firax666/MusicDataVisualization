from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .models import Song
from .serializer import SongSerializer

# Create your views here.

@api_view(['GET'])
def test_health(request):
    return Response("Works")

@api_view(['GET'])
def results(request):
    data = Song.objects.all()
    return Response(data)

@api_view(['GET'])
def get_mock(request):
    data = SongSerializer(Song(name = "Hakuna Matata", label = "test", path="abc.wav", confidence = 2.3, scores = {"happy":31, "sad":95})).data
    return Response(data)