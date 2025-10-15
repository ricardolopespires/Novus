from django.conf import settings # Importando o modelo de usuário do Django
from django.db import models





class Operation(models.Model):
    CHOICE_TYPE = (
        (0, 'sell'),
        (1, 'buy'),
        
    )

    CHOICE_ORDER =(
        ('market', 'market'),
        ('sell_limit', 'sell_limit'),
        ('buy_limit', 'buy_limit'),
        ('sell_stop', 'sell_stop'),
        ('buy_stop', 'buy_stop'),
    )
    id = models.IntegerField(primary_key=True)
    magic = models.IntegerField(default=0)
    asset = models.CharField(max_length=60, )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    date = models.DateTimeField(auto_now_add=True )
    type = models.CharField(max_length=20, choices=CHOICE_TYPE, default = 1)
    order = models.CharField(max_length=20, choices=CHOICE_ORDER, default='market')
    volume = models.FloatField()
    price_entry = models.DecimalField(max_digits=10, decimal_places=2)
    sl = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    tp = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    price_departure = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    profit = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    stoploss = models.BooleanField(default=False)
    takeprofit = models.BooleanField(default=False)
    comment = models.TextField(null=True, blank=True)
    

    def save(self, *args, **kwargs):

        if self.profit > 0:
            self.stoploss = False
            self.takeprofit = True
        elif self.profit < 0:
            self.stoploss = True
            self.takeprofit = False

        super(Operation, self).save(*args, **kwargs)
            
        

    def __str__(self):
        return f"{self.type} - {self.profit}"