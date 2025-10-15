# analysis/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .agents import coletar_dados, analyze_market
from .indicators import Indicators
import plotly.graph_objects as go
import pandas as pd


class MarketAnalysisView(APIView):
    def get(self, request, pk):
        """
        Endpoint que realiza análise técnica de um ativo.
        Exemplo de payload:
        {
            "ativo": "PETR4.SA",
            "periodo": "6mo",
            "indicadores": ["RSI", "Tendencia", "Smart_Money"],
            "rsi_buy": 30,
            "rsi_sell": 70,
            "ma_length": 50,
            "swing_length": 20,
            "close_mitigation": false,
            "range_percent": 0.005
        }
        """
        # ====== 1. Parâmetros ======
        ativo = request.data.get('ativo', pk)
        periodo = request.data.get('periodo', '1D')
        indicadores = request.data.get('indicadores', ['RSI', 'Tendencia'])
        rsi_buy = float(request.data.get('rsi_buy', 30))
        rsi_sell = float(request.data.get('rsi_sell', 70))
        ma_length = int(request.data.get('ma_length', 50))
        swing_length = int(request.data.get('swing_length', 20))
        close_mitigation = bool(request.data.get('close_mitigation', False))
        range_percent = float(request.data.get('range_percent', 0.005))

        if not isinstance(indicadores, list) or not indicadores:
            return Response(
                {"error": "O campo 'indicadores' deve ser uma lista não vazia."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # ====== 2. Coleta de dados ======
        try:
            data = coletar_dados(ativo, periodo)
            if data is None or data.empty:
                return Response({"error": f"Nenhum dado encontrado para {ativo}."},
                                status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"error": f"Erro ao coletar dados: {str(e)}"},
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # ====== 3. Cálculo de indicadores ======
        try:
            ind = Indicators(data)
            indicators_df = ind.generate_signals(
                indicadores,
                rsi_buy=rsi_buy,
                rsi_sell=rsi_sell,
                ma_length=ma_length,
                swing_length=swing_length,
                close_mitigation=close_mitigation,
                range_percent=range_percent
            )
        except Exception as e:
            return Response({"error": f"Erro ao calcular indicadores: {str(e)}"},
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # ====== 4. Geração de gráfico interativo ======
        try:
            fig = go.Figure()
            fig.add_trace(go.Candlestick(
                x=data.index,
                open=data['open'],
                high=data['high'],
                low=data['low'],
                close=data['close'],
                name='OHLC'
            ))

            # Média móvel (opcional)
            if 'Media_Movel' in indicadores and f'MA_{ma_length}' in indicators_df.columns:
                fig.add_trace(go.Scatter(
                    x=indicators_df.index,
                    y=indicators_df[f'MA_{ma_length}'],
                    name=f'MA_{ma_length}',
                    line=dict(width=1.5, dash='dot')
                ))

            fig.update_layout(
                title=f"Análise Técnica: {ativo}",
                xaxis_title="Data",
                yaxis_title="Preço",
                template="plotly_dark",
                height=600
            )

            graph_html = fig.to_html(full_html=False)
        except Exception as e:
            graph_html = f"<p>Erro ao gerar gráfico: {str(e)}</p>"

        # ====== 5. Análise com IA (opcional) ======
        try:
            analysis = analyze_market(ativo, indicadores)
        except Exception as e:
            analysis = f"Erro na análise de IA: {str(e)}"

        # ====== 6. Resposta final ======
        try:
            response_data = {
                "ativo": ativo,
                "periodo": periodo,
                "indicadores": indicadores,
                "ultima_atualizacao": str(data.index[-1]) if not data.empty else None,
                "dados": indicators_df.tail(10).to_dict(orient='records'),
                "grafico_html": graph_html,
                "analise": analysis
            }
            return Response(response_data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": f"Erro ao montar resposta: {str(e)}"},
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)
