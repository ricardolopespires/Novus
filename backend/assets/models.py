from django.db import models

# Create your models here.


class Asset(models.Model):

    SECTOR_CHOICES = (
        ("Tecnologia da Informação", "Tecnologia da Informação"),
        ("Saúde", "Saúde"),
        ("Financeiro", "Financeiro"),
        ("Consumo Discricionário", "Consumo Discricionário"),
        ("Consumo Básico", "Consumo Básico"),
        ("Indústria", "Indústria"),
        ("Energia", "Energia"),
        ("Materiais", "Materiais"),
        ("Serviços de Utilidade Pública", "Serviços de Utilidade Pública"),
        ("Imobiliário", "Imobiliário"),
        ("Comunicação", "Comunicação"),
        ("Transporte", "Transporte"),
        ("Tecnologia Ambiental", "Tecnologia Ambiental"),
        ("Turismo e Lazer", "Turismo e Lazer"),
        ("Varejo", "Varejo"),
        ("Alimentos e Bebidas", "Alimentos e Bebidas"),
        ("Farmacêutico", "Farmacêutico"),
        ("Automotivo", "Automotivo"),
        ("Mineração", "Mineração"),
        ("Biotecnologia", "Biotecnologia"),
        ("Aeroespacial", "Aeroespacial"),
        ("Publicidade e Mídia", "Publicidade e Mídia"),
        )

    # Corrigido: removido o '/' do upload_to
    # para evitar problemas de caminho de arquivo
    ASSET_TYPE_CHOICES = (
        ("Currency", "Currency"),
        ("Stock", "Stock"),
        ("Commoditie", "Commoditie"),
        ("Index", "Index"),
        ("Crypto", "Crypto"),
        ("Bond", "Bond"),
        ("Real Estate", "Real Estate"),
        ("ETF", "ETF"),
    )

    name = models.CharField(max_length=255)
    asset_type = models.CharField(max_length=20, choices=ASSET_TYPE_CHOICES, default="Currency")
    category = models.CharField(
        max_length=50,
        choices=SECTOR_CHOICES,
        default="Financeiro",
        verbose_name="Categoria"
    )
    symbol = models.CharField(max_length=10)
    img = models.ImageField(upload_to='image', blank=True, null=True)  # Corrigido: removido o '/'
    signal_4h = models.CharField(max_length=255, blank=True, null=True)
    signal_1d = models.CharField(max_length=255, blank=True, null=True)
    signal_1w = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.asset_type} - {self.name}"




class AtivoRecomendado(models.Model):
    symbol = models.CharField(max_length=10, unique=True)
    name = models.CharField(max_length=100)
    sector = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    change = models.FloatField()  # Variação em percentual
    recommendation = models.CharField(max_length=10,)
    target = models.DecimalField(max_digits=10, decimal_places=2,)
    analyst = models.CharField(max_length=100, blank=True)
    rating = models.FloatField()  # Avaliação de 0 a 5
    image = models.URLField()
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=False)



    def save(self, *args, **kwargs):

        if self.recommendation == "buy":
            self.recommendation = "COMPRA"
        elif self.recommendation == "sell":
            self.recommendation = "VENDA"

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.symbol} - {self.recommendation}"



