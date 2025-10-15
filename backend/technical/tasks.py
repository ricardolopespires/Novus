from huey.contrib.djhuey import task
import requests
from django.utils import timezone
from .models import MinhaTabela



@task()
def updatedAssets():
    try:
        registro = MinhaTabela.objects.get(id=registro_id)
        resposta = requests.get('https://api.exemplo.com/dados', params={'id': registro_id})
        
        if resposta.status_code == 200:
            dados = resposta.json()
            registro.campo1 = dados.get('campo1')
            registro.campo2 = dados.get('campo2')
            registro.atualizado_em = timezone.now()
            registro.save()
        else:
            # Lógica de erro
            pass
    except Exception as e:
        # Log de erro, retry opcional
        raise e
