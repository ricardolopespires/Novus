import os
import django
import requests

# Inicializa o Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from economic.models import Country, Currency, Language, RegionalBloc  # Usa os modelos reais

def fetch_api_data():
    API_URL = "https://www.apicountries.com/countries"
    try:
        response = requests.get(API_URL)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        print(f"[ERRO] Falha ao buscar dados da API: {e}")
        return []

def process_country(item):
    name = item.get("name")

    if Country.objects.filter(name=name).exists():
        print(f"[INFO] País '{name}' já cadastrado. Pulando.")
        return

    try:
        borders = item.get('borders', [])
        if not isinstance(borders, list):
            borders = []

        country = Country.objects.create(
            name=name,
            oficial=item.get('official', ''),
            top_level_domain=item.get('topLevelDomain', []),
            alpha2Code=item.get('alpha2Code'),
            alpha3Code=item.get('alpha3Code'),
            calling_codes=item.get('callingCodes', []),
            capital=item.get('capital'),
            alt_spellings=item.get('altSpellings', []),
            subregion=item.get('subregion'),
            region=item.get('region'),
            population=item.get('population'),
            latlng=item.get('latlng', []),
            demonym=item.get('demonym'),
            area=item.get('area'),
            timezones=item.get('timezones', []),
            borders=borders,
            native_name=item.get('nativeName'),
            numeric_code=item.get('numericCode'),
            flag_svg=item.get('flags', {}).get('svg'),
            flag_png=item.get('flags', {}).get('png'),
            flag=item.get('flag'),
            translations=item.get('translations', {}),
            cioc=item.get('cioc'),
            independent=item.get('independent'),
            coatOfArms="",  # Será preenchido via .save()
        )

        # Currencies
        for cur in item.get('currencies', []):
            if not cur.get('code'):
                continue
            currency, _ = Currency.objects.get_or_create(
                code=cur['code'],
                defaults={
                    'name': cur.get('name'),
                    'symbol': cur.get('symbol'),
                }
            )
            country.currencies.add(currency)

        # Languages
        for lang in item.get('languages', []):
            if not lang.get('iso639_2'):
                continue
            language, _ = Language.objects.get_or_create(
                iso639_2=lang['iso639_2'],
                defaults={
                    'iso639_1': lang.get('iso639_1'),
                    'name': lang.get('name'),
                    'native_name': lang.get('nativeName'),
                }
            )
            country.languages.add(language)

        # Regional Blocs
        for bloc in item.get('regionalBlocs', []):
            if not bloc.get('acronym'):
                continue
            rb, _ = RegionalBloc.objects.get_or_create(
                acronym=bloc['acronym'],
                defaults={'name': bloc.get('name')}
            )
            country.regional_blocs.add(rb)

        country.save()  # Isso executa sua lógica personalizada (tradução e API coatOfArms)
        print(f"[SUCESSO] País '{name}' cadastrado com sucesso.")

    except Exception as e:
        print(f"[ERRO] Erro ao cadastrar país '{name}': {e}")

def main():
    data = fetch_api_data()
    print(f"[INFO] Iniciando importação de {len(data)} países.")
    for item in data:
        process_country(item)
    print("[FIM] Importação concluída.")

if __name__ == "__main__":
    main()
