from django.utils import timezone
from django.db import models

# Create your models here.






class Elliot(models.Model):
    asset = models.CharField(max_length=100, unique=True)
    start = models.CharField(max_length=100, blank=True, null=True)
    open = models.DecimalField(max_digits=20, decimal_places=10, blank=True, null=True)
    partial = models.DecimalField(max_digits=20, decimal_places=10, blank=True, null=True)
    close = models.DecimalField(max_digits=20, decimal_places=10, blank=True, null=True) 
    img = models.URLField(blank=True, null=True) 
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True) 
    is_active = models.BooleanField(default=True)
    take_profit = models.DecimalField(max_digits=20, decimal_places=10, blank=True, null=True)
    stop_loss = models.DecimalField(max_digits=20, decimal_places=10, blank=True, null=True)


    def __str__(self):
        return f"{self.asset} - {self.start} - {self.open} - {self.partial} - {self.close} - {self.take_profit} - {self.stop_loss}"
    class Meta:
        verbose_name = "Elliot"
        verbose_name_plural = "Elliots"
        ordering = ['-created_at']       


class TrendFollowers(models.Model):

    CHOICES_TIMEFRAMES = (       
        ('1h', '1 Hora'),
        ('4h', '4 Horas'),
        ('1d', '1 Dia'),
        ('1w', '1 Semana'),
    )    
    
    symbol = models.CharField(max_length=100, blank=True, null=True)
    name = models.CharField(max_length=100, blank=True, null=True)
    img = models.URLField(blank=True, null=True) 
    timeframe = models.CharField(max_length=2, choices=CHOICES_TIMEFRAMES, default='1h')
    days = models.CharField(max_length=10, blank=True, null=True) # Campo para armazenar a quantidade de dias desde o updated_at
    price = models.DecimalField(max_digits=20, decimal_places=10, blank=True, null=True)  
    signal = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True) 
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.symbol} - {self.signal}"
    
    class Meta:
        verbose_name = "Trend Followers"
        verbose_name_plural = "Trend Followers"
        ordering = ['-created_at']

    def get_days_since_update(self):
        """Retorna quantos dias se passaram desde o updated_at"""
        if self.updated_at:
            delta = timezone.now() - self.updated_at
            return delta.days
        return 0  # Retorna 0 se 'updated_at' for None

    def save(self, *args, **kwargs):
        # Atualiza o campo 'days' automaticamente com a quantidade de dias desde updated_at
        self.days = str(self.get_days_since_update())
        super().save(*args, **kwargs)
