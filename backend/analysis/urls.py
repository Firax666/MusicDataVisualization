from django.urls import path
from .views import test_health, results, get_mock, get_by_id, SongCreate

urlpatterns = [
    path('health/',view=test_health, name="test_health"),
    path('all/',view=results, name="results"),
    path('test_mock/',view=get_mock, name="mock"),
    path('',view=get_by_id, name="id"),
    path('upload/',view=SongCreate.as_view(), name="upload")
]