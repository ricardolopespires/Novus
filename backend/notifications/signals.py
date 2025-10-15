# notifications/signals.py

from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Notification
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from .serializers import NotificationSerializer

@receiver(post_save, sender=Notification)
def notify_clients(sender, instance, created, **kwargs):
    if created:
        channel_layer = get_channel_layer()
        data = NotificationSerializer(instance).data
        async_to_sync(channel_layer.group_send)(
            "notifications",
            {
                "type": "send_notification",
                "content": data
            }
        )
