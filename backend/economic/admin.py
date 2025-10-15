# Register your models here.
from django.contrib import admin
from .models import Currency, Language, RegionalBloc, Country

# Admin configuration for Currency
@admin.register(Currency)
class CurrencyAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'symbol')  # Columns to display in the list view
    search_fields = ('code', 'name')  # Fields to search in the admin
    list_filter = ('code',)  # Filters for the list view
    ordering = ('code',)  # Default sorting

# Admin configuration for Language
@admin.register(Language)
class LanguageAdmin(admin.ModelAdmin):
    list_display = ('iso639_1', 'iso639_2', 'name', 'native_name')
    search_fields = ('iso639_1', 'iso639_2', 'name', 'native_name')
    list_filter = ('iso639_1', 'iso639_2')
    ordering = ('name',)

# Admin configuration for RegionalBloc
@admin.register(RegionalBloc)
class RegionalBlocAdmin(admin.ModelAdmin):
    list_display = ('acronym', 'name')
    search_fields = ('acronym', 'name')
    list_filter = ('acronym',)
    ordering = ('acronym',)

# Admin configuration for Country
@admin.register(Country)
class CountryAdmin(admin.ModelAdmin):
    # Custom method to display ManyToMany fields
    def get_currencies(self, obj):
        return ", ".join([currency.code for currency in obj.currencies.all()])
    get_currencies.short_description = 'Currencies'

    def get_languages(self, obj):
        return ", ".join([language.name for language in obj.languages.all()])
    get_languages.short_description = 'Languages'

    def get_regional_blocs(self, obj):
        return ", ".join([bloc.acronym for bloc in obj.regional_blocs.all()])
    get_regional_blocs.short_description = 'Regional Blocs'

    list_display = (
        'name', 'alpha2Code', 'alpha3Code', 'capital', 'region', 'subregion',
        'population', 'get_currencies', 'get_languages', 'get_regional_blocs', 'independent'
    )
    search_fields = ('name', 'alpha2Code', 'alpha3Code', 'capital', 'region', 'subregion')
    list_filter = ('region', 'subregion', 'independent')
    ordering = ('name',)

    # Fields to display in the admin form
    fields = (
        'name', 'top_level_domain', 'alpha2Code', 'alpha3Code', 'calling_codes',
        'capital', 'alt_spellings', 'region', 'subregion', 'population',
        'latlng', 'demonym', 'area', 'timezones', 'borders', 'native_name',
        'numeric_code', 'flag_svg', 'flag_png', 'flag', 'currencies',
        'languages', 'translations', 'regional_blocs', 'cioc', 'independent'
    )

    # Use filter_horizontal for ManyToMany fields to improve usability
    filter_horizontal = ('currencies', 'languages', 'regional_blocs')

    # Optional: Make JSON fields more readable (if using a JSON editor widget)
    # If you have a custom JSON editor widget, you can specify it here
    # For simplicity, JSON fields are editable as text by default