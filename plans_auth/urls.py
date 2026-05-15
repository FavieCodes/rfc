from django.urls import path
from .views import DevTokenView

urlpatterns = [
    path('dev-token/', DevTokenView.as_view(), name='dev-token'),
]
