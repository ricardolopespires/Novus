# analysis/indicators.py
import pandas as pd
import yfinance as yf
from pandas_ta import rsi, sma
from .smartmoneyconcepts import SmartMoneyConcepts


class Indicators:
    def __init__(self, data: pd.DataFrame):
        if not isinstance(data, pd.DataFrame):
            raise ValueError("O parâmetro 'data' deve ser um pandas DataFrame")

        required_columns = ['open', 'high', 'low', 'close']
        if not all(col in data.columns for col in required_columns):
            raise ValueError(f"O DataFrame deve conter as colunas: {required_columns}")

        self.data = data.copy()
        self.indicators = {}

    # ==========================================================
    # Indicadores Tradicionais
    # ==========================================================
    def calculate_rsi(self, length=14):
        self.indicators['RSI'] = rsi(self.data['close'], length=length)
        return self.indicators['RSI']

    def calculate_moving_average(self, length=50, type='sma'):
        if type == 'sma':
            self.indicators[f'MA_{length}'] = sma(self.data['close'], length=length)
        elif type == 'ema':
            self.indicators[f'EMA_{length}'] = self.data['close'].ewm(span=length, adjust=False).mean()
        else:
            raise ValueError("Tipo de média móvel deve ser 'sma' ou 'ema'")
        return self.indicators.get(f'MA_{length}') or self.indicators.get(f'EMA_{length}')

    def calculate_trend(self, ma_length=50):
        ma = self.calculate_moving_average(length=ma_length)
        tendencia = []
        for close, ma_value in zip(self.data['close'], ma):
            if pd.isna(ma_value):
                tendencia.append('Neutro')
            elif close > ma_value:
                tendencia.append('Alta')
            elif close < ma_value:
                tendencia.append('Baixa')
            else:
                tendencia.append('Neutro')
        self.indicators['Tendencia'] = pd.Series(tendencia, index=self.data.index)
        return self.indicators['Tendencia']

    # ==========================================================
    # Smart Money Concepts (SMC)
    # ==========================================================
    def calculate_smc(self, swing_length=50, close_mitigation=False, range_percent=0.01):
        smc = SmartMoneyConcepts(self.data)
        smc_df = smc.apply_smc(
            swing_length=swing_length,
            close_mitigation=close_mitigation,
            range_percent=range_percent
        )

        self.indicators.update({
            'BOS': smc_df['bos'],
            'CHoCH': smc_df['choch'],
            'Order_Block': smc_df['order_block'],
            'Equal_Highs': smc_df['equal_highs'],
            'Equal_Lows': smc_df['equal_lows'],
        })

        # Gera um sinal simplificado de direção
        signals = []
        for _, row in smc_df.iterrows():
            if row['bos'] == 1 and row['order_block'] == 1:
                signals.append('Compra')
            elif row['bos'] == -1 and row['order_block'] == -1:
                signals.append('Venda')
            else:
                signals.append('Neutro')

        smc_df['SMC_Sinal'] = signals
        self.indicators['SMC_Sinal'] = smc_df['SMC_Sinal']

        return smc_df

    # ==========================================================
    # Agregador Geral
    # ==========================================================
    def get_all_indicators(self, indicator_list, **kwargs):
        results = {}

        for indicator in indicator_list:
            if indicator == 'RSI':
                results['RSI'] = self.calculate_rsi(length=kwargs.get('rsi_length', 14))

            elif indicator == 'Media_Movel':
                results[f'MA_{kwargs.get("ma_length", 50)}'] = self.calculate_moving_average(
                    length=kwargs.get('ma_length', 50),
                    type=kwargs.get('ma_type', 'sma')
                )

            elif indicator == 'Tendencia':
                results['Tendencia'] = self.calculate_trend(ma_length=kwargs.get('ma_length', 50))

            elif indicator == 'Smart_Money':
                smc_df = self.calculate_smc(
                    swing_length=kwargs.get('swing_length', 50),
                    close_mitigation=kwargs.get('close_mitigation', False),
                    range_percent=kwargs.get('range_percent', 0.01)
                )
                results.update(smc_df)

        return pd.DataFrame(results, index=self.data.index)

    # ==========================================================
    # Geração de Sinais
    # ==========================================================
    def generate_signals(self, indicator_list, **kwargs):
        indicators_df = self.get_all_indicators(indicator_list, **kwargs)
        signals = []

        for _, row in indicators_df.iterrows():
            if 'Smart_Money' in indicator_list and row.get('SMC_Sinal') == 'Compra':
                signals.append('Compra')
            elif 'Smart_Money' in indicator_list and row.get('SMC_Sinal') == 'Venda':
                signals.append('Venda')
            elif 'RSI' in indicator_list and row.get('RSI', 50) < kwargs.get('rsi_buy', 30):
                signals.append('Compra')
            elif 'RSI' in indicator_list and row.get('RSI', 50) > kwargs.get('rsi_sell', 70):
                signals.append('Venda')
            elif 'Tendencia' in indicator_list and row.get('Tendencia') == 'Alta':
                signals.append('Compra')
            elif 'Tendencia' in indicator_list and row.get('Tendencia') == 'Baixa':
                signals.append('Venda')
            else:
                signals.append('Neutro')

        indicators_df['Signal'] = signals
        return indicators_df
