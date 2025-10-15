from rest_framework import serializers
from .models import Asset, AtivoRecomendado



class AssetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Asset
        fields = ['id', 'name', 'symbol', 'img', 'signal_4h', 'signal_1d', 'signal_1w', ]




class AtivoRecomendadoSerializer(serializers.ModelSerializer):
    class Meta:
        model = AtivoRecomendado
        fields = '__all__'