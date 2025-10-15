from django.urls import path
from .views import TrendFollowersListCreateAPIView
from .views import TrendFollowersDetailAPIView
from .views import TrendFollowersByTimeframeAPIView
from .views import SignalCheckView



app_name = 'technical'

urlpatterns = [
    path('trendfollowers/', TrendFollowersListCreateAPIView.as_view(), name='trendfollowers-list-create'),
    path('trendfollowers/<str:pk>/<str:timeframe>/', TrendFollowersDetailAPIView.as_view(), name='trendfollowers-detail'),
    path('trendfollowers/<str:pk>/<str:timeframe>/timeframe/', TrendFollowersByTimeframeAPIView.as_view(), name='trendfollowers-by-timeframe'),
    path('trendfollowers/signals/check/<str:pk>/', SignalCheckView.as_view(), name='signal-check'),
]


