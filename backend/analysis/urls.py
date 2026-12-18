from django.urls import path
from .views import test_health, results, get_mock, get_by_id, SongCreate, get_TSNE_all, get_TSNE_random

urlpatterns = [
    path('health/',view=test_health, name="test_health"),
    path('all/',view=results, name="results"),
    path('test_mock/',view=get_mock, name="mock"),
    path('',view=get_by_id, name="id"),
    path('upload/',view=SongCreate.as_view(), name="upload"),
    path('all_TSNE/',view=get_TSNE_all, name="tsne_all"),
    path('random_TSNE/<int:amount>',view=get_TSNE_random, name="tsne_random"),
]