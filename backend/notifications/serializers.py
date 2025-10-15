from rest_framework import serializers
from .models import Notification

class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = '__all__'

    def create(self, validated_data):
        # Aqui você pode adicionar lógica extra, se necessário
        # Exemplo: log, envio de email, etc.
        notification = Notification.objects.create(**validated_data)
        return notification
    
    def update(self, instance, validated_data):
        return super().update(instance, validated_data)
