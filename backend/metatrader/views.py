from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .connector import ConectorMT5
from .serializers import SaldoSerializer, PosicaoSerializer, TickSerializer, OHLCSerializer
from datetime import datetime
import pandas as pd


class SaldoView(APIView):
    def get(self, request):
        # Configurar sua conta MT5 aqui
        MT5 = ConectorMT5(conta=25217820, senha=";yVpdeP2cct@", servidor="Tickmill-Demo")
        MT5.conectar()
        saldo = MT5.obter_saldo_conta()
        if saldo is None:
            return Response({"error": "Não foi possível obter o saldo"}, status=status.HTTP_400_BAD_REQUEST)
        serializer = SaldoSerializer({"balance": saldo})
        return Response(serializer.data)



class PosicoesView(APIView):
    def get(self, request):
        MT5 = ConectorMT5(conta=25217820, senha=";yVpdeP2cct@", servidor="Tickmill-Demo")
        MT5.conectar()
        posicoes = MT5.obter_posicoes_abertas()
        df = pd.DataFrame([p._asdict() for p in posicoes])
        df['time'] = pd.to_datetime(df['time'], unit='s')
        df.drop(['time_update', 'time_msc', 'time_update_msc', 'external_id'], axis=1, inplace=True)
        
        # Converter para lista de dicionários (DRF-friendly)
        dados = df.to_dict(orient='records')

        return Response(dados, status=200)



class TickView(APIView):
    def get(self, request, simbolo):
        # Configurar sua conta MT5 aqui
        MT5 = ConectorMT5(conta=25217820, senha=";yVpdeP2cct@", servidor="Tickmill-Demo")
        MT5.conectar()
        tick = MT5.obter_tick(simbolo)
        if tick is None:
            return Response({"error": f"Não foi possível obter tick para {simbolo}"}, status=status.HTTP_400_BAD_REQUEST)
        serializer = TickSerializer({
            "bid": tick.bid,
            "ask": tick.ask,
            "last": tick.last,
            "time": tick.time
        })
        return Response(serializer.data)

class OHLCView(APIView):
    def get(self, request, simbolo, timeframe):
        MT5 = ConectorMT5(conta=25217820, senha=";yVpdeP2cct@", servidor="Tickmill-Demo")
        MT5.conectar()
        num_bars = int(request.GET.get("num_bars", 100))
        timeframe = int(request.GET.get("timeframe", timeframe))  # 1 = M1
        df = MT5.ohlc(simbolo, num_bars=num_bars, timeframe=timeframe)
        if df is None:
            return Response({"error": "Erro ao obter OHLC"}, status=status.HTTP_400_BAD_REQUEST)
        serializer = OHLCSerializer(df.to_dict(orient="records"), many=True)
        return Response(serializer.data)
