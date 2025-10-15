from googletrans import Translator
import requests
from django.db import models

class Currency(models.Model):
    code = models.CharField(max_length=10)
    name = models.CharField(max_length=100)
    symbol = models.CharField(max_length=10)


    class Meta:
        verbose_name = "moeda"
        verbose_name_plural = "moedas"


    def __str__(self):
        return f'{self.name}'



class Language(models.Model):
    iso639_1 = models.CharField(max_length=10, null=True, blank=True)
    iso639_2 = models.CharField(max_length=10)
    name = models.CharField(max_length=100)
    native_name = models.CharField(max_length=100)

    class Meta:
        verbose_name = "Idioma"
        verbose_name_plural = "Idiomas"

    def ___str__(self):
        return f'{self.name}'
    
    def save(self, *args, **kwargs):
        try:
            # Traduz apenas se necessário
            if self.name:
                translator = Translator()
                translated = translator.translate(self.name, dest='pt')
                self.name = translated.text                      

        except Exception as e:
            raise ValidationError(f"Erro ao tentar traduzir ou buscar dados da API: {e}")

        super().save(*args, **kwargs)
    

class RegionalBloc(models.Model):
    acronym = models.CharField(max_length=10)
    name = models.CharField(max_length=100)



    def save(self, *args, **kwargs):
        try:
            # Traduz apenas se necessário
            if self.name:
                translator = Translator()
                translated = translator.translate(self.name, dest='pt')
                self.name = translated.text                      

        except Exception as e:
            raise ValidationError(f"Erro ao tentar traduzir ou buscar dados da API: {e}")

        super().save(*args, **kwargs)


    class meta:
        verbose_name = "Região"
        verbose_name_plural = "Regiões"


    def __str__(self):
        return f'{self.name}'


class Country(models.Model):
    name = models.CharField(max_length=100)
    oficial = models.CharField(max_length=40, blank = True, null = True)
    top_level_domain = models.JSONField()
    alpha2Code = models.CharField(max_length=2)
    alpha3Code = models.CharField(max_length=3)
    calling_codes = models.JSONField()
    capital = models.CharField(max_length=100, blank=True, null=True)
    alt_spellings = models.JSONField()
    subregion = models.CharField(max_length=100)
    region = models.CharField(max_length=100)
    population = models.BigIntegerField()
    latlng = models.JSONField()
    demonym = models.CharField(max_length=100)
    area = models.FloatField(null=True, blank=True)
    timezones = models.JSONField()
    borders = models.JSONField()
    native_name = models.CharField(max_length=100)
    numeric_code = models.CharField(max_length=10)
    flag_svg = models.URLField()
    flag_png = models.URLField()
    flag = models.URLField()
    coatOfArms = models.URLField(blank = True, null = True)

    currencies = models.ManyToManyField(Currency)
    languages = models.ManyToManyField(Language)
    translations = models.JSONField()
    regional_blocs = models.ManyToManyField(RegionalBloc)
    cioc = models.CharField(max_length=10, blank = True, null = True)
    independent = models.BooleanField()




    def save(self, *args, **kwargs):
        try:
            # Traduz apenas se necessário
            if self.name:
                translator = Translator()
                translated = translator.translate(self.name, dest='pt')
                self.name = translated.text

            # Busca dados oficiais apenas se não preenchido
            if not self.oficial and self.alpha2Code:
                url = f"https://restcountries.com/v3.1/alpha/{self.alpha2Code}"
                response = requests.get(url)
                response.raise_for_status()
                data = response.json()

                if isinstance(data, list) and data:
                    self.oficial = data[0].get("translations", {}).get("por", {}).get("official", self.oficial)

                try:

                    if isinstance(data, list) and data:
                        self.coatOfArms = data[0]["coatOfArms"]["png"]
                except:
                    pass        

        except Exception as e:
            raise ValidationError(f"Erro ao tentar traduzir ou buscar dados da API: {e}")

        super().save(*args, **kwargs)


    class Meta:
        verbose_name = "País"
        verbose_name_plural = "Paises"



    def ___str__(self):
        return f'{self.name}'