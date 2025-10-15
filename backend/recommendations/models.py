from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.exceptions import ValidationError




class NotificationChoices:
    """Escolhas para os campos de notificação"""
    
    NOTIFICATION_TYPES = (
        ('INFO', 'Informação'),
        ('WARNING', 'Aviso'),
        ('ERROR', 'Erro'),
        ('SUCCESS', 'Sucesso'),
    )

    STATUS_CHOICES = (
        ('UNREAD', 'Não lida'),
        ('READ', 'Lida'),
    )

    SIGNAL_CHOICES = (
        ('BUY', 'Compra'),
        ('SELL', 'Venda'),
        ('HOLD', 'Manter'),
    )



class Recommendation(models.Model):
    """Notificação de recomendações de ativos"""

    # Dados do ativo
    name = models.CharField(
        max_length=100, blank=True, verbose_name='Nome',
        help_text='Nome do ativo relacionado (ex.: Magazine Luiza)'
    )
    sector = models.CharField(
        max_length=50, blank=True, verbose_name='Setor',
        help_text='Setor do ativo (ex.: Varejo, Tecnologia)'
    )
    
    symbol = models.CharField(
        max_length=20, blank=True, verbose_name='Símbolo',
        help_text='Código do ativo (ex.: MGLU3)'
    )

    # Informações de notificação
    notification_type = models.CharField(
        max_length=20,
        choices=NotificationChoices.NOTIFICATION_TYPES,
        default='INFO',
        verbose_name='Tipo de Notificação',
        db_index=True
    )
    status = models.CharField(
        max_length=20,
        choices=NotificationChoices.STATUS_CHOICES,
        default='UNREAD',
        verbose_name='Status',
        db_index=True
    )
    signal = models.CharField(
        max_length=20,
        choices=NotificationChoices.SIGNAL_CHOICES,
        null=True, blank=True,
        verbose_name='Sinal',
        help_text='Sinal de trading (Compra, Venda, Manter)',
        db_index=True
    )

    # Métricas financeiras
    price = models.DecimalField(
        max_digits=10, decimal_places=2,
        null=True, blank=True, verbose_name='Preço'
    )
    change = models.DecimalField(
        max_digits=5, decimal_places=2,
        null=True, blank=True, verbose_name='Variação (%)'
    )
    target_price = models.DecimalField(
        max_digits=10, decimal_places=2,
        null=True, blank=True, verbose_name='Preço Alvo'
    )
    rating = models.DecimalField(
        max_digits=3, decimal_places=1,
        null=True, blank=True, verbose_name='Rating',
        help_text='Nota de 0 a 5'
    )

    # Informações adicionais
    analyst = models.CharField(
        max_length=100, blank=True, verbose_name='Analista'
    )
    image = models.URLField(
        max_length=200, blank=True, null=True, verbose_name='Imagem'
    )
    link = models.URLField(
        max_length=200, blank=True, null=True, verbose_name='Link'
    )
    elliot = models.BooleanField(
        default=False, verbose_name='Elliot',
        help_text='Baseado em análise de Elliott'
    )
    is_active = models.BooleanField(
        default=True, verbose_name='Ativo'
    )

    # Metadados
    created_at = models.DateTimeField(
        default=timezone.now, verbose_name='Criado em', db_index=True
    )
    updated_at = models.DateTimeField(
        auto_now=True, verbose_name='Atualizado em'
    )

    class Meta:
        verbose_name = 'Notificação'
        verbose_name_plural = 'Notificações'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['analyst', 'status']),
            models.Index(fields=['symbol', 'status']),
            models.Index(fields=['created_at', 'notification_type']),
            models.Index(fields=['symbol', 'signal']),
        ]

    def __str__(self):
        user_display = self.analyst or 'Desconhecido'
        return f"{self.symbol or 'Ativo'} - {user_display}"

    def clean(self):
        if not self.symbol.strip():
            raise ValidationError({'symbol': 'O símbolo não pode estar vazio.'})
        if self.rating is not None and not (0 <= self.rating <= 5):
            raise ValidationError({'rating': 'O rating deve estar entre 0 e 5.'})

    def mark_as_read(self):
        if self.status != 'READ':
            self.status = 'READ'
            self.save(update_fields=['status'])

    @classmethod
    def create_notification(cls, **kwargs):
        """
        Cria uma notificação com validações básicas
        Campos esperados: analyst, symbol, notification_type, signal, price, change, target_price, rating, image, link
        """
        notification_type = kwargs.get('notification_type', 'INFO')
        signal = kwargs.get('signal')

        if notification_type not in dict(NotificationChoices.NOTIFICATION_TYPES):
            raise ValueError(f"Tipo de notificação inválido: {notification_type}")

        if signal and signal not in dict(NotificationChoices.SIGNAL_CHOICES):
            raise ValueError(f"Sinal inválido: {signal}")

        return cls.objects.create(**kwargs)

    @classmethod
    def create_trading_notification(cls, *, symbol, name, sector, signal, timeframe='1d',
                                    price=None, change=None, target_price=None,
                                    analyst=None, rating=None, image=None, link=None):
        """
        Cria uma notificação baseada em análise de trading
        """
        if signal not in dict(NotificationChoices.SIGNAL_CHOICES):
            raise ValueError(f"Sinal inválido: {signal}")

        notification_type_map = {
            'BUY': 'SUCCESS',
            'SELL': 'WARNING',
            'HOLD': 'INFO'
        }
        notification_type = notification_type_map.get(signal, 'INFO')

        return cls.create_notification(
            symbol=symbol,
            name=name,
            sector=sector,
            signal=signal,
            notification_type=notification_type,
            price=price,
            change=change,
            target_price=target_price,
            analyst=analyst,
            rating=rating,
            image=image,
            link=link
        )


class UserNotificationSettings(models.Model):
    """Configurações de notificação de um usuário"""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='recommendaions_settings',
        verbose_name='Usuário',
        primary_key=True
    )
    email_notifications = models.BooleanField(default=True, verbose_name='Email')
    push_notifications = models.BooleanField(default=True, verbose_name='Push')
    sms_notifications = models.BooleanField(default=False, verbose_name='SMS')

    class Meta:
        verbose_name = 'Configuração de Notificação'
        verbose_name_plural = 'Configurações de Notificações'
        indexes = [models.Index(fields=['user'])]

    def __str__(self):
        user_display = getattr(self.user, 'email', getattr(self.user, 'first_name', 'Usuário'))
        return f"Configurações de {user_display}"

    @classmethod
    def get_or_create_for_user(cls, user):
        return cls.objects.get_or_create(user=user)[0]
