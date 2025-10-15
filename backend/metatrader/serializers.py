from rest_framework import serializers

class SaldoSerializer(serializers.Serializer):
    balance = serializers.FloatField()

class PosicaoSerializer(serializers.Serializer):
    ticket = serializers.IntegerField()
    symbol = serializers.CharField()
    volume = serializers.FloatField()
    price_open = serializers.FloatField()
    type = serializers.IntegerField()
    profit = serializers.FloatField()

class TickSerializer(serializers.Serializer):
    bid = serializers.FloatField()
    ask = serializers.FloatField()
    last = serializers.FloatField()
    time = serializers.DateTimeField()

class OHLCSerializer(serializers.Serializer):
    time = serializers.DateTimeField()
    open = serializers.FloatField()
    high = serializers.FloatField()
    low = serializers.FloatField()
    close = serializers.FloatField()
