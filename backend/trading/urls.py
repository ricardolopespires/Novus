




from django.urls import path
from .views import TradingOperationList, TradingOperationDetail

urlpatterns = [
    path('list/operations/', TradingOperationList.as_view(), name='trading-operation-list'),
    path('operation/<int:pk>/', TradingOperationDetail.as_view(), name='trading-operation-detail'),
]