from django.contrib import admin
from .models import TradingOperation

@admin.register(TradingOperation)
class TradingOperationAdmin(admin.ModelAdmin):
    list_display = ('asset', 'operation_type', 'created', 'updated','strategy', 'entry_price', 'quantity', 'taxes')
    list_filter = ('operation_type', 'strategy', 'created')
    search_fields = ('asset', 'observations')
    ordering = ('-created',)
    readonly_fields = ('id',)
    fieldsets = (
        (None, {
            'fields': ('created','updated', 'asset', 'operation_type', 'quantity')
        }),
        ('Financial Details', {
            'fields': ('entry_price', 'stop_loss', 'take_profit', 'taxes')
        }),
        ('Strategy & Notes', {
            'fields': ('strategy', 'observations')
        }),
    )