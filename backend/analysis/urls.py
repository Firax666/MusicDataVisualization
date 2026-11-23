from django.urls import path
from .views import test_health, results, get_mock

urlpatterns = [
    path('health/',view=test_health, name="test_health"),
    path('all/',view=results, name="results"),
    path('test_mock/',view=get_mock, name="mock")
]