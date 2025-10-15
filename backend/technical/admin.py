from django.contrib import admin

# Register your models here.

from .models import  TrendFollowers





@admin.register(TrendFollowers)
class Signal4hAdmin(admin.ModelAdmin):
    list_display = ['symbol', 'timeframe','created_at', 'updated_at', 'price', 'signal']
    search_fields = ['symbol', 'signal','timeframe']
    list_filter = ['symbol','timeframe','created_at', 'updated_at']
    readonly_fields = ['created_at', 'updated_at']

