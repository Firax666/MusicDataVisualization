from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.generics import CreateAPIView
from rest_framework import status
from .models import Song, SongTSNE
from .serializer import SongSerializer, SongTSNESerializer

import json

class SongCreate(CreateAPIView):
    queryset = Song.objects.all()
    serializer_class = SongSerializer
    parser_classes = [MultiPartParser,FormParser]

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

@api_view(['POST'])
def get_by_id(request):
    id = request.data.get("id")
    data = SongSerializer(Song.objects.get(id=id)).data
    return Response(data)

@api_view(['GET'])
def get_TSNE_all(request):
    data = SongTSNESerializer(SongTSNE.objects.all(), many=True).data
    return Response(data)

@api_view(['GET'])
def get_TSNE_random(request,amount):
    # amount = request.data.get("amount")
    # may lag on larger tables
    data = SongTSNESerializer(SongTSNE.objects.order_by("?")[:amount], many=True).data
    return Response(data)