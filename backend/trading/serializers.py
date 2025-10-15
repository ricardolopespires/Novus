
from rest_framework import serializers
from .models import TradingOperation

class TradingOperationSerializer(serializers.ModelSerializer):
    class Meta:
        model = TradingOperation
        fields = '__all__'
        read_only_fields = ('id',)  # ID is auto-generated