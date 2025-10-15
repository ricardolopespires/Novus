
from .views import SaldoView, PosicoesView, TickView, OHLCView
from django.urls import path
from . import views


app_name = "metatrader"

urlpatterns = [

    path("saldo/", SaldoView.as_view(), name="saldo"),
    path("posicoes/", PosicoesView.as_view(), name="posicoes"),
    path("tick/<str:simbolo>/", TickView.as_view(), name="tick"),
    path("ohlc/<str:simbolo>/<int:timeframe>/", OHLCView.as_view(), name="ohlc"),

]