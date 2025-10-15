from rest_framework import serializers
from .models import Operation


class OperationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Operation
        fields = '__all__'
        read_only_fields = ['id', 'user', 'date', 'stoploss', 'takeprofit']