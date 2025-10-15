from django.db import models
from django.core.validators import MinValueValidator








class TradingOperation(models.Model):
    OPERATION_TYPE_CHOICES = (
        ('compra', 'Compra'),
        ('venda', 'Venda'),
    )
    STRATEGY_CHOICES = (
        ('scalping', 'Scalping'),
        ('day_trading', 'Day Trading'),
        ('swing_trading', 'Swing Trading'),
        ('position_trading', 'Position Trading'),
        ('breakout', 'Breakout'),
        ('reversao', 'Reversão'),
        ('tendencia', 'Tendência'),
        ('suporte_resistencia', 'Suporte/Resistência'),
    )

    
    image = models.CharField(max_length=255, blank=True, null=True)  # Optional image field
    asset = models.CharField(max_length=20)  # Increased for flexibility
    operation_type = models.CharField(max_length=10, choices=OPERATION_TYPE_CHOICES)
    quantity = models.PositiveIntegerField()
    entry_price = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(0)]
    )
    stop_loss = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(0)]
    )
    take_profit = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(0)]
    )
    strategy = models.CharField(max_length=20, choices=STRATEGY_CHOICES, default='scalping')
    taxes = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(0)]
    )
    observations = models.TextField(blank=True)
    created = models.DateField()
    updated = models.DateField(auto_now=True)

    def __str__(self):
        return f"{self.asset} - {self.get_operation_type_display()} ({self.date}) - {self.strategy}"

    def calculate_profit_loss(self):
        if self.operation_type == 'compra':
            return (self.take_profit - self.entry_price) * self.quantity - self.taxes
        elif self.operation_type == 'venda':
            return (self.entry_price - self.take_profit) * self.quantity - self.taxes
        return 0

    class Meta:
        indexes = [
            models.Index(fields=['created']),
            models.Index(fields=['asset']),
        ]