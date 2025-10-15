from rest_framework import serializers
from .models import TrendFollowers

class TrendFollowersSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrendFollowers
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']

    def create(self, validated_data):
        instance = super().create(validated_data)
        instance.save()  # Isso chama o save() do model que já atualiza o campo `days`
        return instance
    
    
    def update(self, instance, validated_data):
        instance = super().update(instance, validated_data)
        instance.save()  # Isso chama o save() do model que já atualiza o campo `days`
        return instance