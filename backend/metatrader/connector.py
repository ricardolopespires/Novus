
from datetime import datetime, timedelta
import MetaTrader5 as mt5
import pandas as pd
import logging
import time


# Configuração do logger
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ConectorMT5:
    def __init__(self, conta, senha, servidor, timeout=30000, max_tentativas_reconexao=5):
        self.conta = conta
        self.senha = senha
        self.servidor = servidor
        self.timeout = timeout
        self.max_tentativas_reconexao = max_tentativas_reconexao
        self.conectado = False

    def conectar(self):
        if not mt5.initialize():
            logger.error("Falha ao inicializar o MT5")
            return False
        if not mt5.login(self.conta, password=self.senha, server=self.servidor, timeout=self.timeout):
            logger.error(f"Erro ao fazer login: {mt5.last_error()}")
            return False
        self.conectado = True
        logger.info("Conexão com MT5 estabelecida!")
        return True

    def desconectar(self):
        mt5.shutdown()
        self.conectado = False
        logger.info("Desconectado do MT5")

    def reconectar(self):
        tentativas = 0
        while tentativas < self.max_tentativas_reconexao:
            logger.warning(f"Tentativa de reconexão {tentativas + 1}/{self.max_tentativas_reconexao}")
            if self.conectar():
                return True
            tentativas += 1
            time.sleep(5)
        logger.error("Falha ao reconectar após %d tentativas", self.max_tentativas_reconexao)
        return False

    def verificar_conexao(self):
        if not self.conectado or not mt5.account_info():
            logger.warning("Conexão perdida, tentando reconectar...")
            self.desconectar()
            return self.reconectar()
        return True

    def obter_saldo_conta(self):
        if not self.verificar_conexao():
            return None
        info_conta = mt5.account_info()
        if info_conta:
            return info_conta.balance
        else:
            logger.error(f"Erro ao obter informações da conta: {mt5.last_error()}")
            return None

    def obter_posicoes_abertas(self):
        if not self.verificar_conexao():
            return []
        posicoes = mt5.positions_get()
        if posicoes is None:
            logger.error(f"Erro ao obter posições: {mt5.last_error()}")
            return []
        return posicoes

    def obter_info_simbolo(self, simbolo):
        if not self.verificar_conexao():
            return None
        info = mt5.symbol_info(simbolo)
        if info is None:
            logger.error(f"Símbolo {simbolo} não encontrado: {mt5.last_error()}")
        return info

    def obter_tick(self, simbolo):
        if not self.verificar_conexao():
            return None
        tick = mt5.symbol_info_tick(simbolo)
        if tick is None:
            logger.error(f"Erro ao obter tick para {simbolo}: {mt5.last_error()}")
        return tick

    def executar_ordem(self, requisicao):
        if not self.verificar_conexao():
            return None
        resultado = mt5.order_send(requisicao)
        if resultado.retcode != mt5.TRADE_RETCODE_DONE:
            logger.error(f"Erro ao enviar ordem: {resultado.comment}")
            return None
        logger.info(f"Ordem executada: {resultado}")
        return resultado

    def ohlc(self, symbol, num_bars, timeframe=mt5.TIMEFRAME_M1):
        if not self.verificar_conexao():
            logger.error("Conexão MT5 inválida ao obter dados OHLC")
            return None
        if not self.obter_info_simbolo(symbol):
            logger.error(f"Símbolo {symbol} não disponível")
            return None
        start_bar = 0
        bars = mt5.copy_rates_from_pos(symbol, timeframe, start_bar, num_bars)
        dataset  = pd.DataFrame(bars)
        dataset['time'] = pd.to_datetime(dataset['time'], unit  = 's')
        dataset['time'] = dataset['time'] + timedelta(hours =7)
        dataset = dataset.drop(columns=['spread','real_volume','tick_volume'])
        return dataset

    def obter_historico_trades(self, simbolo=None, data_inicio=None, data_fim=None):
        if not self.verificar_conexao():
            logger.error("Conexão MT5 inválida ao obter histórico de trades")
            return []
        
        if data_inicio is None:
            data_inicio = datetime.now() - timedelta(days=30)
        if data_fim is None:
            data_fim = datetime.now()
        
        deals = mt5.history_deals_get(date_from=data_inicio, date_to=data_fim)
        if deals is None:
            logger.error(f"Erro ao obter histórico de trades: {mt5.last_error()}")
            return []
        
        if simbolo:
            deals = [deal for deal in deals if deal.symbol == simbolo]
        
        return list(deals)
