import pandas as pd
import numpy as np
import plotly.graph_objects as go


class SmartMoneyConcepts:
    """
    Implementação dos principais conceitos Smart Money (SMC)
    - BOS (Break of Structure)
    - CHoCH (Change of Character)
    - Order Blocks
    - Equal Highs / Lows (liquidez)
    - Mitigação de blocos de ordem
    """

    def __init__(self, data: pd.DataFrame):
        self.data = data.copy()
        self.data = self.data.rename(columns=str.lower)
        if not all(col in self.data.columns for col in ["open", "high", "low", "close"]):
            raise ValueError("DataFrame deve conter colunas: open, high, low, close")

        # Campos base
        self.data["swing_high"] = np.nan
        self.data["swing_low"] = np.nan
        self.data["bos"] = False
        self.data["choch"] = False
        self.data["order_block"] = np.nan
        self.data["equal_highs"] = False
        self.data["equal_lows"] = False

    # ---------------------------------------------------------
    # 🧩 Funções auxiliares
    # ---------------------------------------------------------
    def _find_swings(self, length=3):
        highs = self.data["high"]
        lows = self.data["low"]

        for i in range(length, len(self.data) - length):
            if highs[i] == max(highs[i - length:i + length + 1]):
                self.data.loc[self.data.index[i], "swing_high"] = highs[i]
            if lows[i] == min(lows[i - length:i + length + 1]):
                self.data.loc[self.data.index[i], "swing_low"] = lows[i]

    def _detect_bos_and_choch(self):
        swing_highs = self.data["swing_high"].dropna()
        swing_lows = self.data["swing_low"].dropna()

        last_high = None
        last_low = None
        structure = "bullish"  # tendência inicial

        for i in range(1, len(self.data)):
            high = self.data["high"].iloc[i]
            low = self.data["low"].iloc[i]
            prev_close = self.data["close"].iloc[i - 1]

            # Detecta BOS (continuação da estrutura)
            if structure == "bullish" and high > self.data["high"].iloc[i - 1]:
                self.data.loc[self.data.index[i], "bos"] = True
                last_high = high

            elif structure == "bearish" and low < self.data["low"].iloc[i - 1]:
                self.data.loc[self.data.index[i], "bos"] = True
                last_low = low

            # Detecta CHoCH (mudança de estrutura)
            if structure == "bullish" and low < prev_close:
                structure = "bearish"
                self.data.loc[self.data.index[i], "choch"] = True
            elif structure == "bearish" and high > prev_close:
                structure = "bullish"
                self.data.loc[self.data.index[i], "choch"] = True

    def _detect_order_blocks(self):
        """
        Marca candles como potenciais blocos de ordem:
        - Bullish OB: última vela bearish antes de BOS
        - Bearish OB: última vela bullish antes de BOS
        """
        for i in range(2, len(self.data)):
            if self.data["bos"].iloc[i]:
                # Bullish OB
                if self.data["close"].iloc[i] > self.data["open"].iloc[i]:
                    self.data.loc[self.data.index[i - 1], "order_block"] = "bearish_OB"
                else:
                    self.data.loc[self.data.index[i - 1], "order_block"] = "bullish_OB"

    def _detect_equal_highs_lows(self, threshold=0.0005):
        """
        Identifica equal highs/lows (liquidez)
        threshold define o desvio percentual aceitável
        """
        highs = self.data["high"]
        lows = self.data["low"]

        for i in range(1, len(self.data)):
            if abs(highs[i] - highs[i - 1]) / highs[i - 1] < threshold:
                self.data.loc[self.data.index[i], "equal_highs"] = True
            if abs(lows[i] - lows[i - 1]) / lows[i - 1] < threshold:
                self.data.loc[self.data.index[i], "equal_lows"] = True

    # ---------------------------------------------------------
    # ⚙️ Execução completa
    # ---------------------------------------------------------
    def apply_smc(self, swing_length=3):
        """
        Aplica todos os conceitos Smart Money e retorna o DataFrame anotado
        """
        self._find_swings(length=swing_length)
        self._detect_bos_and_choch()
        self._detect_order_blocks()
        self._detect_equal_highs_lows()
        return self.data

    # ---------------------------------------------------------
    # 📊 Plotly Visualization
    # ---------------------------------------------------------
    def plot_smc(self):
        fig = go.Figure()

        # Candlestick
        fig.add_trace(go.Candlestick(
            x=self.data.index,
            open=self.data["open"],
            high=self.data["high"],
            low=self.data["low"],
            close=self.data["close"],
            name="Preço"
        ))

        # BOS e CHoCH
        bos_points = self.data[self.data["bos"]]
        choch_points = self.data[self.data["choch"]]

        fig.add_trace(go.Scatter(
            x=bos_points.index, y=bos_points["high"],
            mode="markers+text", text="BOS", textposition="top center",
            marker=dict(color="green", size=10), name="BOS"
        ))

        fig.add_trace(go.Scatter(
            x=choch_points.index, y=choch_points["low"],
            mode="markers+text", text="CHoCH", textposition="bottom center",
            marker=dict(color="red", size=10), name="CHoCH"
        ))

        # Equal Highs / Lows
        eq_high = self.data[self.data["equal_highs"]]
        eq_low = self.data[self.data["equal_lows"]]

        fig.add_trace(go.Scatter(
            x=eq_high.index, y=eq_high["high"],
            mode="markers", marker=dict(color="orange", symbol="triangle-up", size=8),
            name="Equal Highs"
        ))
        fig.add_trace(go.Scatter(
            x=eq_low.index, y=eq_low["low"],
            mode="markers", marker=dict(color="blue", symbol="triangle-down", size=8),
            name="Equal Lows"
        ))

        fig.update_layout(title="Smart Money Concepts (SMC)",
                          xaxis_title="Tempo",
                          yaxis_title="Preço",
                          template="plotly_dark",
                          height=700)

        return fig
