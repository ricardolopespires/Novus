from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.utils.timezone import now

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer




class Notification(models.Model):    
    title = models.CharField(max_length=255)
    message = models.TextField()    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now = True)
    notification_type = models.CharField(max_length=50, choices=(
        ('system', 'System'),
        ('message', 'Message'),
        ('alert', 'Alert'),
        ('task', 'Task'),
        ('marketing', 'Marketing'),
    ))
    is_read = models.BooleanField(default=False)



    def save(self, *args, **kwargs):
        today = now().date()
        exists = Notification.objects.filter(
            title=self.title,
            created_at__date=today
        ).exists()

        if exists and not self.pk:
            return

        super().save(*args, **kwargs)

        # WebSocket - realtime
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            'notifications',
            {
                'type': 'send_notification',
                'title': self.title,
                'message': self.message,
                'notification_type': self.notification_type,
                'created_at': self.created_at.isoformat(),
            }
        )
