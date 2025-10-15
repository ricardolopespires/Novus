# serializers.py
from rest_framework import serializers
from .models import Currency, Language, RegionalBloc, Country

class CurrencySerializer(serializers.ModelSerializer):
    class Meta:
        model = Currency
        fields = '__all__'

class LanguageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Language
        fields = '__all__'

class RegionalBlocSerializer(serializers.ModelSerializer):
    class Meta:
        model = RegionalBloc
        fields = '__all__'

class CountrySerializer(serializers.ModelSerializer):
    currencies = CurrencySerializer(many=True, read_only=True)
    languages = LanguageSerializer(many=True, read_only=True)
    regional_blocs = RegionalBlocSerializer(many=True, read_only=True)

    class Meta:
        model = Country
        fields = '__all__'
