from django.urls import path
from .views import CurrencyAPIView, LanguageAPIView, RegionalBlocAPIView, CountryAPIView


app_name = 'economic'




urlpatterns = [
    path('currencies/', CurrencyAPIView.as_view()),
    path('currencies/<int:pk>/', CurrencyAPIView.as_view()),

    path('languages/', LanguageAPIView.as_view()),
    path('languages/<int:pk>/', LanguageAPIView.as_view()),

    path('regional-blocs/', RegionalBlocAPIView.as_view()),
    path('regional-blocs/<int:pk>/', RegionalBlocAPIView.as_view()),

    path('countries/', CountryAPIView.as_view()),
    path('countries/<int:pk>/', CountryAPIView.as_view()),


]