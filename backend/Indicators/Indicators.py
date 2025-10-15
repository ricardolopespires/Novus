import pandas as pd
import yfinance as yf
from pandas_ta import rsi, sma
from smartmoneyconcepts import smc

class Indicators:
    def __init__(self, data):
        """
        Inicializa a classe com um DataFrame de dados OHLCV.
        
        Parâmetros:
        - data: DataFrame pandas com colunas ['open', 'high', 'low', 'close', 'volume']
        """
        # Verifica se data é um DataFrame válido
        if not isinstance(data, pd.DataFrame):
            raise ValueError("O parâmetro 'data' deve ser um pandas DataFrame")
        required_columns = ['open', 'high', 'low', 'close']
        if not all(col in data.columns for col in required_columns):
            raise ValueError(f"O DataFrame deve conter as colunas: {required_columns}")
        
        self.data = data.copy()  # Faz uma cópia para evitar modificar o original
        self.indicators = {}  # Dicionário para armazenar resultados dos indicadores

    def calculate_rsi(self, length=14):
        """
        Calcula o RSI (Relative Strength Index).
        
        Parâmetros:
        - length: Período do RSI (padrão: 14)
        
        Retorna:
        - DataFrame com coluna 'RSI'
        """
        self.indicators['RSI'] = rsi(self.data['close'], length=length)
        return self.indicators['RSI']

    def calculate_moving_average(self, length=50, type='sma'):
        """
        Calcula Média Móvel (Simples ou Exponencial).
        
        Parâmetros:
        - length: Período da média móvel (padrão: 50)
        - type: Tipo de média ('sma' para simples, 'ema' para exponencial)
        
        Retorna:
        - DataFrame com coluna 'MA_{length}'
        """
        if type == 'sma':
            self.indicators[f'MA_{length}'] = sma(self.data['close'], length=length)
        elif type == 'ema':
            self.indicators[f'EMA_{length}'] = self.data['close'].ewm(span=length, adjust=False).mean()
        else:
            raise ValueError("Tipo de média móvel deve ser 'sma' ou 'ema'")
        return self.indicators[f'MA_{length}']

    def calculate_trend(self, ma_length=50):
        """
        Determina a tendência com base no preço em relação à média móvel.
        
        Parâmetros:
        - ma_length: Período da média móvel para comparação (padrão: 50)
        
        Retorna:
        - DataFrame com coluna 'Tendencia' ('Alta', 'Baixa', 'Neutro')
        """
        self.calculate_moving_average(length=ma_length)
        self.indicators['Tendencia'] = [
            'Alta' if row['close'] > row[f'MA_{ma_length}'] else 
            'Baixa' if row['close'] < row[f'MA_{ma_length}'] else 
            'Neutro' for index, row in self.data.join(self.indicators[f'MA_{ma_length}']).iterrows()
        ]
        return pd.Series(self.indicators['Tendencia'], index=self.data.index)

    def calculate_smc(self, swing_length=50, close_mitigation=False, range_percent=0.01):
        """
        Calcula indicadores Smart Money Concepts (FVG, OB, BOS, Liquidity).
        
        Parâmetros:
        - swing_length: Janela para swings (padrão: 50)
        - close_mitigation: Mitigar Order Blocks pelo close (True) ou high/low (False)
        - range_percent: % para detectar clusters de liquidez (padrão: 0.01)
        
        Retorna:
        - DataFrame com colunas ['FVG', 'OB', 'BOS', 'Liquidity', 'SMC_Sinal']
        """
        # Calcula swings
        swings = smc.swing_highs_lows(self.data, swing_length=swing_length)
        
        # Fair Value Gaps
        fvg_df = smc.fvg(self.data, join_consecutive=True)
        self.indicators['FVG'] = fvg_df['FVG']  # 1 (bullish), -1 (bearish), 0 (nenhum)
        self.indicators['FVG_Top'] = fvg_df['Top']
        self.indicators['FVG_Bottom'] = fvg_df['Bottom']
        
        # Order Blocks
        ob_df = smc.ob(self.data, swings, close_mitigation=close_mitigation)
        self.indicators['OB'] = ob_df['OB']  # 1 (bullish), -1 (bearish)
        self.indicators['OB_Top'] = ob_df['Top']
        self.indicators['OB_Bottom'] = ob_df['Bottom']
        
        # Break of Structure
        structure_df = smc.bos_choch(self.data, swings, close_break=True)
        self.indicators['BOS'] = structure_df['BOS']  # 1 (bullish), -1 (bearish)
        
        # Liquidity
        liquidity_df = smc.liquidity(self.data, swings, range_percent=range_percent)
        self.indicators['Liquidity'] = liquidity_df['Liquidity']  # 1 (bullish), -1 (bearish)
        
        # Sinal SMC combinado
        combined_df = pd.DataFrame({
            'FVG': self.indicators['FVG'],
            'OB': self.indicators['OB'],
            'BOS': self.indicators['BOS'],
            'Liquidity': self.indicators['Liquidity']
        }, index=self.data.index)
        
        self.indicators['SMC_Sinal'] = [
            'Compra' if (row['FVG'] == 1 and row['OB'] == 1 and row['BOS'] == 1) else 
            'Venda' if (row['FVG'] == -1 and row['OB'] == -1 and row['BOS'] == -1) else 
            'Neutro' for index, row in combined_df.iterrows()
        ]
        
        return pd.DataFrame({
            'FVG': self.indicators['FVG'],
            'OB': self.indicators['OB'],
            'BOS': self.indicators['BOS'],
            'Liquidity': self.indicators['Liquidity'],
            'SMC_Sinal': self.indicators['SMC_Sinal']
        })

    def get_all_indicators(self, indicator_list, **kwargs):
        """
        Calcula múltiplos indicadores especificados.
        
        Parâmetros:
        - indicator_list: Lista de indicadores ['RSI', 'Media_Movel', 'Tendencia', 'Smart_Money']
        - kwargs: Parâmetros adicionais (ex.: rsi_length, ma_length, swing_length)
        
        Retorna:
        - DataFrame com todos os indicadores calculados
        """
        results = {}
        for indicator in indicator_list:
            if indicator == 'RSI':
                results['RSI'] = self.calculate_rsi(length=kwargs.get('rsi_length', 14))
            elif indicator == 'Media_Movel':
                results[f'MA_{kwargs.get("ma_length", 50)}'] = self.calculate_moving_average(
                    length=kwargs.get('ma_length', 50), type=kwargs.get('ma_type', 'sma')
                )
            elif indicator == 'Tendencia':
                results['Tendencia'] = self.calculate_trend(ma_length=kwargs.get('ma_length', 50))
            elif indicator == 'Smart_Money':
                smc_results = self.calculate_smc(
                    swing_length=kwargs.get('swing_length', 50),
                    close_mitigation=kwargs.get('close_mitigation', False),
                    range_percent=kwargs.get('range_percent', 0.01)
                )
                results.update(smc_results)
        
        return pd.DataFrame(results, index=self.data.index)

    def generate_signals(self, indicator_list, **kwargs):
        """
        Gera sinais de compra/venda com base nos indicadores.
        
        Parâmetros:
        - indicator_list: Lista de indicadores a considerar
        - kwargs: Parâmetros para indicadores e regras de sinal
        
        Retorna:
        - DataFrame com coluna 'Signal' (Compra, Venda, Neutro)
        """
        indicators_df = self.get_all_indicators(indicator_list, **kwargs)
        signals = []
        
        for index, row in indicators_df.iterrows():
            if 'Smart_Money' in indicator_list and row.get('SMC_Sinal') == 'Compra':
                signals.append('Compra')
            elif 'Smart_Money' in indicator_list and row.get('SMC_Sinal') == 'Venda':
                signals.append('Venda')
            elif 'RSI' in indicator_list and row['RSI'] < kwargs.get('rsi_buy', 30):
                signals.append('Compra')
            elif 'RSI' in indicator_list and row['RSI'] > kwargs.get('rsi_sell', 70):
                signals.append('Venda')
            elif 'Tendencia' in indicator_list and row['Tendencia'] == 'Alta':
                signals.append('Compra')
            elif 'Tendencia' in indicator_list and row['Tendencia'] == 'Baixa':
                signals.append('Venda')
            else:
                signals.append('Neutro')
        
        indicators_df['Signal'] = signals
        return indicators_df

# Exemplo de uso
if __name__ == "__main__":
    # Coleta de dados
    ativo = 'BTC-USD'
    data = yf.download(ativo, period='1y')
    data.columns = data.columns.str.lower()
    
    # Inicializa a classe
    ind = Indicators(data)
    
    # Calcula indicadores
    indicator_list = ['RSI', 'Media_Movel', 'Tendencia', 'Smart_Money']
    results = ind.get_all_indicators(
        indicator_list,
        rsi_length=14,
        ma_length=50,
        ma_type='sma',
        swing_length=20,
        close_mitigation=True,
        range_percent=0.005
    )
    
    # Gera sinais
    signals = ind.generate_signals(
        indicator_list,
        rsi_buy=30,
        rsi_sell=70
    )
    
    print("Últimos 5 registros com indicadores e sinais:")
    print(signals.tail())