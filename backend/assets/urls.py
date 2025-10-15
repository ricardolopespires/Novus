from django.urls import path
from .views import (
    CurrencyList, CurrencyDetail,
    StockList, StockDetail,
    CommodityList, CommodityDetail,
    IndexList, IndexDetail,
    CryptoList, CryptoDetail,
    RecommendationAPIView,
    SignalCheckView,
    AssetList,
    AtivoListCreateAPIView,
    AtivoDetailAPIView
    
)

app_name = 'assets'

# URL patterns for the assets app
# This file defines the URL routing for the assets application, including endpoints for currencies, stocks, commodities, indices, and recommendations.
# Each URL pattern is associated with a specific view that handles the request and returns the appropriate response.
urlpatterns = [

    # Asset endpoints
    path('list/', AssetList.as_view(), name='asset-list'),

    #Crypto endpoints
    path('crypto/<int:pk>/list/', CryptoList.as_view(), name="cripto-list"),
    path('crypto/<str:pk>/', CryptoDetail.as_view(), name="cripto-detils"),
  
    # Currency endpoints
    path('currencies/<int:pk>/list/', CurrencyList.as_view(), name='currency-list'),
    path('currencies/<str:pk>/', CurrencyDetail.as_view(), name='currency-detail'),
    
    # Stock endpoints
    path('stocks/<int:pk>/list/', StockList.as_view(), name='stock-list'),
    path('stocks/<int:pk>/', StockDetail.as_view(), name='stock-detail'),
    
    # Commoditie endpoints
    path('commodities/<int:pk>/list/', CommodityList.as_view(), name='commoditie-list'),
    path('commodities/<int:pk>/', CommodityDetail.as_view(), name='commoditie-detail'),
    
    # Index endpoints
    path('indices/<int:pk>/list/', IndexList.as_view(), name='index-list'),
    path('indices/<int:pk>/', IndexDetail.as_view(), name='index-detail'),

    # Recommendation endpoint
    path('recommendations/<int:pk>/<str:asset>/', RecommendationAPIView.as_view(), name='recommendations'),

    path('signals/check/<int:pk>/', SignalCheckView.as_view(), name='signal-check'),


    path('recommendations/list/', AtivoListCreateAPIView.as_view(), name='ativo-list-create'),
    path('recommendations/<str:pk>/', AtivoDetailAPIView.as_view(), name='ativo-detail'),
]