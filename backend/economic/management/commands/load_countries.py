import json
from django.core.management.base import BaseCommand

import os





os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
import django


class Command(BaseCommand):
    help = 'Load countries from a JSON file'

    def handle(self, *args, **kwargs):
        with open('countries.json', 'r', encoding='utf-8') as file:
            data = json.load(file)

            for item in data:
                country, created = Country.objects.get_or_create(
                    name=item['name'],
                    defaults={
                        'top_level_domain': item['topLevelDomain'],
                        'alpha2Code': item['alpha2Code'],
                        'alpha3Code': item['alpha3Code'],
                        'calling_codes': item['callingCodes'],
                        'capital': item.get('capital'),
                        'alt_spellings': item['altSpellings'],
                        'subregion': item['subregion'],
                        'region': item['region'],
                        'population': item['population'],
                        'latlng': item['latlng'],
                        'demonym': item['demonym'],
                        'area': item.get('area'),
                        'timezones': item['timezones'],
                        'borders': item['borders'],
                        'native_name': item['nativeName'],
                        'numeric_code': item['numericCode'],
                        'flag_svg': item['flags']['svg'],
                        'flag_png': item['flags']['png'],
                        'flag': item['flag'],
                        'translations': item['translations'],
                        'cioc': item['cioc'],
                        'independent': item['independent'],
                    }
                )

                # Currencies
                for cur in item['currencies']:
                    currency, _ = Currency.objects.get_or_create(
                        code=cur['code'],
                        defaults={
                            'name': cur['name'],
                            'symbol': cur['symbol']
                        }
                    )
                    country.currencies.add(currency)

                # Languages
                for lang in item['languages']:
                    language, _ = Language.objects.get_or_create(
                        iso639_2=lang['iso639_2'],
                        defaults={
                            'iso639_1': lang.get('iso639_1'),
                            'name': lang['name'],
                            'native_name': lang['nativeName']
                        }
                    )
                    country.languages.add(language)

                # Regional Blocs
                for bloc in item.get('regionalBlocs', []):
                    rb, _ = RegionalBloc.objects.get_or_create(
                        acronym=bloc['acronym'],
                        defaults={'name': bloc['name']}
                    )
                    country.regional_blocs.add(rb)

                country.save()
                self.stdout.write(self.style.SUCCESS(f"{country.name} loaded successfully."))
