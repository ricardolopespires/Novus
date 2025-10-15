import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime, timedelta
from langchain.tools import Tool
from langchain_openai import OpenAI
from langchain.prompts import PromptTemplate
from langchain.agents import create_react_agent, AgentExecutor
from .indicators import Indicators
from .smartmoneyconcepts import SmartMoneyConcepts
import logging

logger = logging.getLogger(__name__)


# ==========================================================
# 1️⃣ Conexão e coleta de dados via MetaTrader 5
# ==========================================================
def conectar_mt5():
    """Conecta ou reconecta ao terminal MetaTrader 5."""
    if not mt5.initialize():
        erro = mt5.last_error()
        raise ConnectionError(f"Falha ao conectar ao MetaTrader 5: {erro}")
    return True


def coletar_dados(ativo: str, periodo: str = "6m", timeframe=mt5.TIMEFRAME_H1) -> pd.DataFrame:
    """
    Coleta dados históricos de um ativo via MetaTrader 5.
    :param ativo: símbolo (ex: 'PETR4', 'WINQ25', 'BTCUSD')
    :param periodo: '1m', '3m', '6m', '1y'
    :param timeframe: timeframe do gráfico (ex: mt5.TIMEFRAME_H1)
    :return: DataFrame com colunas [open, high, low, close, volume]
    """
    conectar_mt5()

    # Mapeamento do período
    dias = {"1m": 30, "3m": 90, "6m": 180, "1y": 365}.get(periodo, 180)
    end = datetime.now()
    start = end - timedelta(days=dias)

    rates = mt5.copy_rates_range(ativo, timeframe, start, end)
    if rates is None or len(rates) == 0:
        raise ValueError(f"Nenhum dado encontrado para {ativo} no período {periodo}")

    df = pd.DataFrame(rates)
    df['time'] = pd.to_datetime(df['time'], unit='s')
    df.set_index('time', inplace=True)
    df.rename(columns={'tick_volume': 'volume'}, inplace=True)
    return df[['open', 'high', 'low', 'close', 'volume']]


# ==========================================================
# 2️⃣ Cálculo de indicadores técnicos + Smart Money Concepts
# ==========================================================
def calcular_indicadores(data: pd.DataFrame, indicadores: list, **kwargs):
    """
    Calcula indicadores técnicos e Smart Money Concepts.
    """
    ind = Indicators(data)
    indicadores_df = ind.get_all_indicators(indicadores, **kwargs)

    # Se o usuário solicitou Smart Money Concepts, aplicar também
    if "Smart_Money" in indicadores or "SMC" in indicadores:
        smc = SmartMoneyConcepts(data)
        smc_data = smc.apply_smc(swing_length=kwargs.get("swing_length", 3))
        indicadores_df = indicadores_df.join(
            smc_data[["bos", "choch", "order_block", "equal_highs", "equal_lows"]],
            how="left"
        )

    return indicadores_df.tail(10).to_dict(orient="records")


# ==========================================================
# 3️⃣ Agente LangChain para análise de mercado
# ==========================================================
def create_analysis_agent():
    """
    Cria um agente LangChain com ferramentas de coleta e análise técnica.
    """
    llm = OpenAI(temperature=0.4, model="gpt-4o-mini")

    prompt = PromptTemplate(
        template=(
            "Você é um analista técnico experiente em mercados financeiros.\n"
            "Analise o ativo {ativo} considerando os indicadores: {indicadores}.\n"
            "Os dados recentes dos indicadores são:\n{dados}\n\n"
            "Gere uma análise profissional, em português claro e objetivo, explicando:\n"
            "- Tendência atual do ativo\n"
            "- Presença de padrões técnicos (BOS, CHoCH, OB, RSI, médias)\n"
            "- Recomendação: COMPRA, VENDA ou NEUTRO, com justificativa fundamentada."
        ),
        input_variables=["ativo", "indicadores", "dados"]
    )

    tools = [
        Tool(
            name="Coletar_Dados_MT5",
            func=coletar_dados,
            description="Coleta dados OHLCV de um ativo no MetaTrader 5."
        ),
        Tool(
            name="Calcular_Indicadores",
            func=calcular_indicadores,
            description="Calcula indicadores técnicos (RSI, médias móveis, Smart Money Concepts, etc)."
        ),
    ]

    agent = create_react_agent(llm, tools, prompt)
    return AgentExecutor(agent=agent, tools=tools, verbose=False)


# ==========================================================
# 4️⃣ Execução da análise completa
# ==========================================================
def analyze_market(ativo: str, indicadores: list, periodo: str = "6m", **kwargs) -> str:
    """
    Executa uma análise completa: coleta dados, calcula indicadores e gera texto via LLM.
    """
    try:
        # 1. Coleta e cálculo de indicadores
        logger.info(f"📊 Coletando dados MT5 para {ativo} ({periodo})...")
        dados = coletar_dados(ativo, periodo)
        logger.info(f"✅ Dados coletados: {len(dados)} candles")

        indicadores_data = calcular_indicadores(dados, indicadores, **kwargs)

        # 2. Cria agente e gera análise
        logger.info(f"🤖 Gerando análise de mercado com LLM...")
        agent = create_analysis_agent()
        result = agent.invoke({
            "input": f"Analisar {ativo} tecnicamente com base nos indicadores.",
            "ativo": ativo,
            "indicadores": indicadores,
            "dados": indicadores_data
        })

        saida = result.get("output", "").strip()
        return saida or "Não foi possível gerar uma análise detalhada."
    except Exception as e:
        logger.exception("Erro durante a análise de mercado")
        return f"Erro durante a análise de mercado: {str(e)}"
