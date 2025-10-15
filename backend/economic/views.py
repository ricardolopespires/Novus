from django.shortcuts import render

# Create your views here.
# views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

from .models import Currency, Language, RegionalBloc, Country
from .serializers import (
    CurrencySerializer,
    LanguageSerializer,
    RegionalBlocSerializer,
    CountrySerializer
)

# Base class for common CRUD operations
class BaseAPIView(APIView):
    model = None
    serializer_class = None

    def get(self, request, pk=None):
        if pk:
            instance = get_object_or_404(self.model, pk=pk)
            serializer = self.serializer_class(instance)
        else:
            queryset = self.model.objects.all()
            serializer = self.serializer_class(queryset, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, pk):
        instance = get_object_or_404(self.model, pk=pk)
        serializer = self.serializer_class(instance, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        instance = get_object_or_404(self.model, pk=pk)
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

# Currency API
class CurrencyAPIView(BaseAPIView):
    model = Currency
    serializer_class = CurrencySerializer

# Language API
class LanguageAPIView(BaseAPIView):
    model = Language
    serializer_class = LanguageSerializer

# RegionalBloc API
class RegionalBlocAPIView(BaseAPIView):
    model = RegionalBloc
    serializer_class = RegionalBlocSerializer

# Country API
class CountryAPIView(BaseAPIView):
    model = Country
    serializer_class = CountrySerializer
