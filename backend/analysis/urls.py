# market_analysis/urls.py
from django.urls import path
from analysis.views import MarketAnalysisView

urlpatterns = [
    path('indicators/<str:pk>/', MarketAnalysisView.as_view(), name='market_analysis'),
]



