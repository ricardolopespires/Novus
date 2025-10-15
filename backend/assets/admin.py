from import_export.admin import ImportExportModelAdmin
from django.contrib import admin
from .models import Asset
from .models import AtivoRecomendado

# Register your models here.



@admin.register(Asset)
class AssetAdmin(ImportExportModelAdmin):
    list_display = ['name', "asset_type", 'category', 'symbol','signal_4h', 'signal_1d', 'signal_1w']
    search_fields = ['name', 'symbol']
    list_filter = ['category', 'asset_type']
    list_per_page = 20


from django.contrib import admin
from .models import AtivoRecomendado


@admin.register(AtivoRecomendado)
class AtivoRecomendadoAdmin(admin.ModelAdmin):
    list_display = (
        "symbol", 
        "name", 
        "sector", 
        "price", 
        "change", 
        "recommendation", 
        "target", 
        "analyst", 
        "rating", 
        "is_active", 
        "created", 
        "updated"
    )
    list_filter = (
        "sector", 
        "recommendation", 
        "is_active", 
        "created", 
        "updated"
    )
    search_fields = (
        "symbol", 
        "name", 
        "analyst", 
        "sector"
    )
    list_editable = (
        "recommendation", 
        "target", 
        "analyst", 
        "rating", 
        "is_active"
    )
    readonly_fields = (
        "created", 
        "updated"
    )
    ordering = ("-created",)

    fieldsets = (
        ("Informações Básicas", {
            "fields": ("symbol", "name", "sector", "image")
        }),
        ("Dados de Mercado", {
            "fields": ("price", "change", "recommendation", "target")
        }),
        ("Análise", {
            "fields": ("analyst", "rating")
        }),
        ("Status", {
            "fields": ("is_active", "created", "updated")
        }),
    )
