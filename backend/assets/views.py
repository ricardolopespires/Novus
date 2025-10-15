from rest_framework.permissions import IsAuthenticated
from .recommender import SignalRecommendationSystem
from django.db.models import Avg, Count, Min, Sum, Q
from rest_framework.response import Response
from technical.models import TrendFollowers
from rest_framework.views import APIView
from datetime import datetime, timedelta
from .serializers import AssetSerializer
from contextlib import contextmanager
from .signals import MT5DataAnalyzer
from plataform.models import MT5API
from .services import MT5Connector
from django.db import transaction
from django.conf import settings
from django.utils import timezone
from rest_framework import status
import MetaTrader5 as mt5
from .models import Asset
import logging


from decimal import Decimal

from .serializers import AtivoRecomendadoSerializer
from .models import AtivoRecomendado
from django.shortcuts import get_object_or_404




logger = logging.getLogger(__name__)


class AssetList(APIView):
    def get(self, request):
        assets = Asset.objects.all()
        serializer = AssetSerializer(assets, many=True)
        return Response(serializer.data)
    
    def post(self, request):
        serializer = AssetSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    


class CurrencyList(APIView):
    def get(self, request, pk):
        # Busca a conta MT5 ativa do usuário
        api = MT5API.objects.filter(Q(user_id=pk), Q(is_active=True)).last()
        
        if not api:
            return Response(
                {'error': 'Conta MT5 não encontrada ou inativa'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Inicializa o MT5Connector com as credenciais do usuário
        mt5 = MT5Connector(
            account=api.account,
            password=api.password,
            server=api.server,
            interval="1d"  # Intervalo diário como padrão inicial
        )
        
        # Inicializa e faz login no MT5
        if not mt5.initialize_mt5():
            return Response(
                {'error': 'Falha ao inicializar o MetaTrader 5'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        if not mt5.login():
            return Response(
                {'error': 'Falha no login do MetaTrader 5'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        try:
            currencies = Asset.objects.filter(asset_type='Currency')
            if not currencies:
                return Response(
                    {"message": "Nenhuma currency encontrada"},
                    status=status.HTTP_404_NOT_FOUND
                )

            result_data = []
            
            for currency in currencies:
                try:
                    # Obtém sinais para múltiplos timeframes
                    signals_df = mt5.get_last_signal_by_timeframes(
                        symbol=currency.symbol,
                        timeframes=['4h', '1d', '1wk'],
                        type=None  # Ajuste conforme necessário (e.g., 'stock' para ações)
                    )

                    # Define o símbolo e intervalo padrão para baixar dados
                    mt5.symbol = currency.symbol
                    mt5.set_interval('1d')
                    # Baixa os dados do MT5 (últimos 5 dias)
                    data = mt5.download_data()
                    if data is None or len(data) < 2:
                        logger.warning(f"Dados insuficientes para {currency.symbol}")
                        continue

                    # Pré-processa os dados
                    data = mt5.preprocess_data()

                    # Obtém os preços de fechamento mais recentes
                    today_close = data['close'].iloc[-1]
                    yesterday_close = data['close'].iloc[-2]

                    # Calcula a variação percentual
                    percentage_change = ((today_close - yesterday_close) / yesterday_close) * 100

                    

                    # Extrai sinais para cada timeframe
                    signal_4h = signals_df[signals_df['timeframe'] == '4h']['signal'].iloc[0] if not signals_df[signals_df['timeframe'] == '4h'].empty else "Nenhum sinal"
                    signal_1d = signals_df[signals_df['timeframe'] == '1d']['signal'].iloc[0] if not signals_df[signals_df['timeframe'] == '1d'].empty else "Nenhum sinal"
                    signal_1w = signals_df[signals_df['timeframe'] == '1wk']['signal'].iloc[0] if not signals_df[signals_df['timeframe'] == '1wk'].empty else "Nenhum sinal"


                    # Atualiza os sinais no objeto Asset, se necessário
                    updated = False                 
                    
                    if currency.signal_4h != signal_4h:
                        currency.signal_4h = signal_4h
                        updated = True
                    if currency.signal_1d != signal_1d:
                        currency.signal_1d = signal_1d
                        updated = True
                    if currency.signal_1w != signal_1w:
                        currency.signal_1w = signal_1w
                        updated = True
                    if updated:
                        currency.save()
                        logger.info(f"Sinais atualizados para {currency.symbol}: 4h={signal_4h}, 1d={signal_1d}, 1w={signal_1w}")

                    # Monta os dados do ticker
                    ticker_info = {
                        'id': currency.id,
                        'name': currency.name,
                        'image': f"http://localhost:8000/media/{currency.img}",
                        'symbol': currency.symbol,                        
                        'current_price': round(today_close, 2),
                        'close_24h': round(yesterday_close, 2),
                        'price_change_percentage_24h': round(percentage_change, 2),
                        'total_volume': int(data['tick_volume'].iloc[-1]),  # Volume do MT5
                        'last_update': data.index[-1].strftime('%Y-%m-%d %H:%M:%S'),
                        'open_24h': round(data['open'].iloc[-1], 2),
                        'high_24h': round(data['high'].iloc[-1], 2),
                        'low_24h': round(data['low'].iloc[-1], 2),
                        'signal_4h': signal_4h,
                        'signal_1d': signal_1d,
                        'signal_1w': signal_1w
                    }
                    
                    result_data.append(ticker_info)
                
                except Exception as e:
                    logger.error(f"Erro ao processar {currency.symbol}: {str(e)}")
                    continue

            # Desconecta do MT5 após processar todas as currencies
            mt5.shutdown()

            if not result_data:
                return Response(
                    {"message": "Nenhum dado de mercado disponível"},
                    status=status.HTTP_404_NOT_FOUND
                )

            return Response(result_data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Erro ao processar a requisição: {str(e)}")
            mt5.shutdown()  # Garante desconexão em caso de erro
            return Response(
                {"error": f"Erro ao processar a requisição: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def post(self, request):
        serializer = AssetSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)




class CurrencyDetail(APIView):
    def get_object(self, pk):
        try:
            return Asset.objects.get(symbol=pk)
        except Asset.DoesNotExist:
            return None

    def get(self, request, pk):
        currency = self.get_object(pk)
        if currency is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        serializer = AssetSerializer(currency)
        return Response(serializer.data)

    def put(self, request, pk):
        currency = self.get_object(pk)
        if currency is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        serializer = AssetSerializer(currency, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        currency = self.get_object(pk)
        if currency is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        currency.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

# Stock Views

class StockList(APIView):
    def get(self, request, pk):
        # Busca a conta MT5 ativa do usuário
        api = MT5API.objects.filter(Q(user_id=pk), Q(is_active=True)).last()
        logger.debug(f"MT5 API for user {pk}: {api}")
        
        if not api:
            return Response(
                {'error': 'Conta MT5 não encontrada ou inativa'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Inicializa o MT5Connector com as credenciais do usuário
        mt5 = MT5Connector(
            account=api.account,
            password=api.password,
            server=api.server,
            interval="1d"  # Intervalo diário para dados consistentes
        )
        
        # Inicializa e faz login no MT5
        if not mt5.initialize_mt5():
            return Response(
                {'error': 'Falha ao inicializar o MetaTrader 5'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        if not mt5.login():
            return Response(
                {'error': 'Falha no login do MetaTrader 5'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        try:
            stocks = Asset.objects.filter(asset_type='Stock')
            logger.info(f"Stocks found: {stocks.count()}")
            if not stocks:
                return Response(
                    {"message": "Nenhum stock encontrado"},
                    status=status.HTTP_404_NOT_FOUND
                )

            result_data = []
            
            for stock in stocks:
                try:
                    # Obtém sinais para múltiplos timeframes
                    signals_df = mt5.get_last_signal_by_timeframes(
                        symbol=stock.symbol,
                        timeframes=['4h', '1d', '1wk'],
                        type='stock'  # Define como 'stock' para ações
                    )

                    # Define o símbolo e intervalo padrão para baixar dados
                    mt5.symbol = stock.symbol
                    mt5.set_interval('1d')
                    # Baixa os dados do MT5 (últimos 5 dias)
                    data = mt5.download_data()
                    if data is None or len(data) < 2:
                        logger.warning(f"Dados insuficientes para {stock.symbol}")
                        continue

                    # Pré-processa os dados
                    data = mt5.preprocess_data()

                    # Obtém os preços de fechamento mais recentes
                    today_close = data['close'].iloc[-1]
                    yesterday_close = data['close'].iloc[-2]

                    # Calcula a variação percentual
                    percentage_change = ((today_close - yesterday_close) / yesterday_close) * 100

                    # Extrai sinais para cada timeframe
                    signal_4h = signals_df[signals_df['timeframe'] == '4h']['signal'].iloc[0] if not signals_df[signals_df['timeframe'] == '4h'].empty else "Nenhum sinal"
                    signal_1d = signals_df[signals_df['timeframe'] == '1d']['signal'].iloc[0] if not signals_df[signals_df['timeframe'] == '1d'].empty else "Nenhum sinal"
                    signal_1w = signals_df[signals_df['timeframe'] == '1wk']['signal'].iloc[0] if not signals_df[signals_df['timeframe'] == '1wk'].empty else "Nenhum sinal"

                    # Atualiza os sinais no objeto Asset, se necessário
                    updated = False
                    if stock.signal_4h != signal_4h:
                        stock.signal_4h = signal_4h
                        updated = True
                    if stock.signal_1d != signal_1d:
                        stock.signal_1d = signal_1d
                        updated = True
                    if stock.signal_1w != signal_1w:
                        stock.signal_1w = signal_1w
                        updated = True
                    if updated:
                        stock.save()
                        logger.info(f"Sinais atualizados para {stock.symbol}: 4h={signal_4h}, 1d={signal_1d}, 1w={signal_1w}")

                    # Monta os dados do ticker
                    ticker_info = {
                        'id': stock.id,
                        'name': stock.name,
                        'image': f"{request.build_absolute_uri('/')[:-1]}/media/{stock.img}",  # Use dynamic URL
                        'symbol': stock.symbol,                       
                        'current_price': round(today_close, 2),
                        'close_24h': round(yesterday_close, 2),
                        'price_change_percentage_24h': round(percentage_change, 2),
                        'total_volume': int(data['tick_volume'].iloc[-1]),  # Volume do MT5
                        'last_update': data.index[-1].strftime('%Y-%m-%d %H:%M:%S'),
                        'open_24h': round(data['open'].iloc[-1], 2),
                        'high_24h': round(data['high'].iloc[-1], 2),
                        'low_24h': round(data['low'].iloc[-1], 2),
                        'signal_4h': signal_4h,
                        'signal_1d': signal_1d,
                        'signal_1w': signal_1w
                    }
                    
                    result_data.append(ticker_info)
                
                except Exception as e:
                    logger.error(f"Erro ao processar {stock.symbol}: {str(e)}")
                    continue

            # Desconecta do MT5 após processar todas as ações
            mt5.shutdown()

            if not result_data:
                return Response(
                    {"message": "Nenhum dado de mercado disponível"},
                    status=status.HTTP_404_NOT_FOUND
                )

            return Response(result_data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Erro ao processar a requisição: {str(e)}")
            mt5.shutdown()  # Garante desconexão em caso de erro
            return Response(
                {"error": f"Erro ao processar a requisição: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def post(self, request):
        serializer = AssetSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



class StockDetail(APIView):
    def get_object(self, pk):
        try:
            return Asset.objects.get(pk=pk)
        except Asset.DoesNotExist:
            return None

    def get(self, request, pk):
        stock = self.get_object(pk)
        if stock is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        serializer = AssetSerializer(stock)
        return Response(serializer.data)

    def put(self, request, pk):
        stock = self.get_object(pk)
        if stock is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        serializer = AssetSerializer(stock, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        stock = self.get_object(pk)
        if stock is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        stock.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

# Commodity Views
class CommodityList(APIView):
    def get(self, request, pk):
        # Busca a conta MT5 ativa do usuário
        api = MT5API.objects.filter(Q(user_id=pk), Q(is_active=True)).last()
        logger.debug(f"MT5 API for user {pk}: {api}")
        
        if not api:
            return Response(
                {'error': 'Conta MT5 não encontrada ou inativa'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Inicializa o MT5Connector com as credenciais do usuário
        mt5 = MT5Connector(
            account=api.account,
            password=api.password,
            server=api.server,
            interval="1d"  # Intervalo diário para dados consistentes
        )
        
        # Inicializa e faz login no MT5
        if not mt5.initialize_mt5():
            return Response(
                {'error': 'Falha ao inicializar o MetaTrader 5'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        if not mt5.login():
            return Response(
                {'error': 'Falha no login do MetaTrader 5'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        try:
            commodities = Asset.objects.filter(asset_type='Commoditie')
            logger.debug(f"Commodities found: {commodities.count()}")
            
            if not commodities:
                return Response(
                    {"message": "Nenhuma commodity encontrada"},
                    status=status.HTTP_404_NOT_FOUND
                )

            result_data = []
            
            for commodity in commodities:
                try:
                    # Obtém sinais para múltiplos timeframes
                    signals_df = mt5.get_last_signal_by_timeframes(
                        symbol=commodity.symbol,
                        timeframes=['4h', '1d', '1wk'],
                        type=None  # Commodities não requerem '#', ajuste se necessário
                    )

                    # Define o símbolo e intervalo padrão para baixar dados
                    mt5.symbol = commodity.symbol
                    mt5.set_interval('1d')
                    # Baixa os dados do MT5 (últimos 5 dias)
                    data = mt5.download_data()
                    if data is None or len(data) < 2:
                        logger.warning(f"Dados insuficientes para {commodity.symbol}")
                        continue

                    # Pré-processa os dados
                    data = mt5.preprocess_data()

                    # Obtém os preços de fechamento mais recentes
                    today_close = data['close'].iloc[-1]
                    yesterday_close = data['close'].iloc[-2]

                    # Calcula a variação percentual
                    percentage_change = ((today_close - yesterday_close) / yesterday_close) * 100

                    # Extrai sinais para cada timeframe
                    signal_4h = signals_df[signals_df['timeframe'] == '4h']['signal'].iloc[0] if not signals_df[signals_df['timeframe'] == '4h'].empty else "Nenhum sinal"
                    signal_1d = signals_df[signals_df['timeframe'] == '1d']['signal'].iloc[0] if not signals_df[signals_df['timeframe'] == '1d'].empty else "Nenhum sinal"
                    signal_1w = signals_df[signals_df['timeframe'] == '1wk']['signal'].iloc[0] if not signals_df[signals_df['timeframe'] == '1wk'].empty else "Nenhum sinal"

                    # Atualiza os sinais no objeto Asset, se necessário
                    updated = False
                    if commodity.signal_4h != signal_4h:
                        commodity.signal_4h = signal_4h
                        updated = True
                    if commodity.signal_1d != signal_1d:
                        commodity.signal_1d = signal_1d
                        updated = True
                    if commodity.signal_1w != signal_1w:
                        commodity.signal_1w = signal_1w
                        updated = True
                    if updated:
                        commodity.save()
                        logger.info(f"Sinais atualizados para {commodity.symbol}: 4h={signal_4h}, 1d={signal_1d}, 1w={signal_1w}")

                    # Monta os dados do ticker
                    ticker_info = {
                        'id': commodity.id,
                        'name': commodity.name,
                        'image': f"http://localhost:8000/media/{commodity.img}",
                        'symbol': commodity.symbol,                       
                        'current_price': round(today_close, 2),
                        'close_24h': round(yesterday_close, 2),
                        'price_change_percentage_24h': round(percentage_change, 2),
                        'total_volume': int(data['tick_volume'].iloc[-1]),  # Volume do MT5
                        'last_update': data.index[-1].strftime('%Y-%m-%d %H:%M:%S'),
                        'open_24h': round(data['open'].iloc[-1], 2),
                        'high_24h': round(data['high'].iloc[-1], 2),
                        'low_24h': round(data['low'].iloc[-1], 2),
                        'signal_4h': signal_4h,
                        'signal_1d': signal_1d,
                        'signal_1w': signal_1w
                    }
                    
                    result_data.append(ticker_info)
                
                except Exception as e:
                    logger.error(f"Erro ao processar {commodity.symbol}: {str(e)}")
                    continue

            # Desconecta do MT5 após processar todas as commodities
            mt5.shutdown()

            if not result_data:
                return Response(
                    {"message": "Nenhum dado de mercado disponível"},
                    status=status.HTTP_404_NOT_FOUND
                )

            return Response(result_data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Erro ao processar a requisição: {str(e)}")
            mt5.shutdown()  # Garante desconexão em caso de erro
            return Response(
                {"error": f"Erro ao processar a requisição: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def post(self, request):
        serializer = AssetSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)




class CommodityDetail(APIView):
    def get_object(self, pk):
        try:
            return Asset.objects.get(pk=pk)
        except Asset.DoesNotExist:
            return None

    def get(self, request, pk):
        commodity = self.get_object(pk)
        if commodity is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        serializer = AssetSerializer(commodity)
        return Response(serializer.data)

    def put(self, request, pk):
        commodity = self.get_object(pk)
        if commodity is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        serializer = AssetSerializer(commodity, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        commodity = self.get_object(pk)
        if commodity is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        commodity.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

# Index Views


class IndexList(APIView):
    def get(self, request, pk):
        # Busca a conta MT5 ativa do usuário
        api = MT5API.objects.filter(Q(user_id=pk), Q(is_active=True)).last()
        logger.debug(f"MT5 API for user {pk}: {api}")
        
        if not api:
            return Response(
                {'error': 'Conta MT5 não encontrada ou inativa'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Inicializa o MT5Connector com as credenciais do usuário
        mt5 = MT5Connector(
            account=api.account,
            password=api.password,
            server=api.server,
            interval="1d"  # Intervalo diário para dados consistentes
        )
        
        # Inicializa e faz login no MT5
        if not mt5.initialize_mt5():
            return Response(
                {'error': 'Falha ao inicializar o MetaTrader 5'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        if not mt5.login():
            return Response(
                {'error': 'Falha no login do MetaTrader 5'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        try:
            indices = Asset.objects.filter(asset_type='Index')
            print(f"Indices found: {indices.count()}")
            if not indices:
                return Response(
                    {"message": "Nenhum índice encontrado"},
                    status=status.HTTP_404_NOT_FOUND
                )

            result_data = []
            
            for index in indices:
                try:
                    # Obtém sinais para múltiplos timeframes
                    signals_df = mt5.get_last_signal_by_timeframes(
                        symbol=index.symbol,
                        timeframes=['4h', '1d', '1wk'],
                        type='index'  # Define como 'stock' para índices
                    )

                    # Define o símbolo e intervalo padrão para baixar dados
                    mt5.symbol = index.symbol
                    mt5.set_interval('1d')
                    # Baixa os dados do MT5 (últimos 5 dias)
                    data = mt5.download_data()
                    if data is None or len(data) < 2:
                        logger.warning(f"Dados insuficientes para {index.symbol}")
                        continue

                    # Pré-processa os dados
                    data = mt5.preprocess_data()

                    # Obtém os preços de fechamento mais recentes
                    today_close = data['close'].iloc[-1]
                    yesterday_close = data['close'].iloc[-2]

                    # Calcula a variação percentual
                    percentage_change = ((today_close - yesterday_close) / yesterday_close) * 100

                    # Extrai sinais para cada timeframe
                    signal_4h = signals_df[signals_df['timeframe'] == '4h']['signal'].iloc[0] if not signals_df[signals_df['timeframe'] == '4h'].empty else "Nenhum sinal"
                    signal_1d = signals_df[signals_df['timeframe'] == '1d']['signal'].iloc[0] if not signals_df[signals_df['timeframe'] == '1d'].empty else "Nenhum sinal"
                    signal_1w = signals_df[signals_df['timeframe'] == '1wk']['signal'].iloc[0] if not signals_df[signals_df['timeframe'] == '1wk'].empty else "Nenhum sinal"

                    # Atualiza os sinais no objeto Asset, se necessário
                    updated = False
                    if index.signal_4h != signal_4h:
                        index.signal_4h = signal_4h
                        updated = True
                    if index.signal_1d != signal_1d:
                        index.signal_1d = signal_1d
                        updated = True
                    if index.signal_1w != signal_1w:
                        index.signal_1w = signal_1w
                        updated = True
                    if updated:
                        index.save()
                        logger.info(f"Sinais atualizados para {index.symbol}: 4h={signal_4h}, 1d={signal_1d}, 1w={signal_1w}")

                    # Monta os dados do ticker
                    ticker_info = {
                        'id': index.id,
                        'name': index.name,
                        'image': f"http://localhost:8000/media/{index.img}",
                        'symbol': index.symbol,
                        'current_price': round(today_close, 2),
                        'close_24h': round(yesterday_close, 2),
                        'price_change_percentage_24h': round(percentage_change, 2),
                        'total_volume': int(data['tick_volume'].iloc[-1]),  # Volume do MT5
                        'last_update': data.index[-1].strftime('%Y-%m-%d %H:%M:%S'),
                        'open_24h': round(data['open'].iloc[-1], 2),
                        'high_24h': round(data['high'].iloc[-1], 2),
                        'low_24h': round(data['low'].iloc[-1], 2),
                        'signal_4h': signal_4h,
                        'signal_1d': signal_1d,
                        'signal_1w': signal_1w
                    }
                    
                    result_data.append(ticker_info)
                
                except Exception as e:
                    logger.error(f"Erro ao processar {index.symbol}: {str(e)}")
                    continue

            # Desconecta do MT5 após processar todos os índices
            mt5.shutdown()

            if not result_data:
                return Response(
                    {"message": "Nenhum dado de mercado disponível"},
                    status=status.HTTP_404_NOT_FOUND
                )

            return Response(result_data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Erro ao processar a requisição: {str(e)}")
            mt5.shutdown()  # Garante desconexão em caso de erro
            return Response(
                {"error": f"Erro ao processar a requisição: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def post(self, request):
        serializer = AssetSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)






class IndexDetail(APIView):
    def get_object(self, pk):
        try:
            return Asset.objects.get(pk=pk)
        except Asset.DoesNotExist:
            return None

    def get(self, request, pk):
        index = self.get_object(pk)
        if index is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        serializer = AssetSerializer(index)
        return Response(serializer.data)

    def put(self, request, pk):
        index = self.get_object(pk)
        if index is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        serializer = AssetSerializer(index, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        index = self.get_object(pk)
        if index is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        index.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)



class CryptoList(APIView):
    def get(self, request, pk):
        # Busca a conta MT5 ativa do usuário
        api = MT5API.objects.filter(Q(user_id=pk), Q(is_active=True)).last()
        logger.debug(f"MT5 API for user {pk}: {api}")
        
        if not api:
            return Response(
                {'error': 'Conta MT5 não encontrada ou inativa'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Inicializa o MT5Connector com as credenciais do usuário
        mt5 = MT5Connector(
            account=api.account,
            password=api.password,
            server=api.server,
            interval="1d"  # Intervalo diário para dados consistentes
        )
        
        # Inicializa e faz login no MT5
        if not mt5.initialize_mt5():
            return Response(
                {'error': 'Falha ao inicializar o MetaTrader 5'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        if not mt5.login():
            return Response(
                {'error': 'Falha no login do MetaTrader 5'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        try:
            cryptos = Asset.objects.filter(asset_type='Crypto')
            logger.info(f"Crypto found: {cryptos.count()}")
            if not cryptos:
                return Response(
                    {"message": "Nenhum crypto encontrada"},
                    status=status.HTTP_404_NOT_FOUND
                )

            result_data = []
            
            for crypto in cryptos:
                try:
                    # Obtém sinais para múltiplos timeframes
                    signals_df = mt5.get_last_signal_by_timeframes(
                        symbol=crypto.symbol,
                        timeframes=['4h', '1d', '1wk'],
                        type='crypto'  # Define como 'crypto' para ações
                    )

                    # Define o símbolo e intervalo padrão para baixar dados
                    mt5.symbol = crypto.symbol
                    mt5.set_interval('1d')
                    # Baixa os dados do MT5 (últimos 5 dias)
                    data = mt5.download_data()
                    if data is None or len(data) < 2:
                        logger.warning(f"Dados insuficientes para {crypto.symbol}")
                        continue

                    # Pré-processa os dados
                    data = mt5.preprocess_data()

                    # Obtém os preços de fechamento mais recentes
                    today_close = data['close'].iloc[-1]
                    yesterday_close = data['close'].iloc[-2]

                    # Calcula a variação percentual
                    percentage_change = ((today_close - yesterday_close) / yesterday_close) * 100

                    # Extrai sinais para cada timeframe
                    signal_4h = signals_df[signals_df['timeframe'] == '4h']['signal'].iloc[0] if not signals_df[signals_df['timeframe'] == '4h'].empty else "Nenhum sinal"
                    signal_1d = signals_df[signals_df['timeframe'] == '1d']['signal'].iloc[0] if not signals_df[signals_df['timeframe'] == '1d'].empty else "Nenhum sinal"
                    signal_1w = signals_df[signals_df['timeframe'] == '1wk']['signal'].iloc[0] if not signals_df[signals_df['timeframe'] == '1wk'].empty else "Nenhum sinal"

                    # Atualiza os sinais no objeto Asset, se necessário
                    updated = False
                    if crypto.signal_4h != signal_4h:
                        crypto.signal_4h = signal_4h
                        updated = True
                    if crypto.signal_1d != signal_1d:
                        crypto.signal_1d = signal_1d
                        updated = True
                    if crypto.signal_1w != signal_1w:
                        crypto.signal_1w = signal_1w
                        updated = True
                    if updated:
                        crypto.save()
                        logger.info(f"Sinais atualizados para {crypto.symbol}: 4h={signal_4h}, 1d={signal_1d}, 1w={signal_1w}")

                    # Monta os dados do ticker
                    ticker_info = {
                        'id': crypto.id,
                        'name': crypto.name,
                        'image': f"{request.build_absolute_uri('/')[:-1]}/media/{crypto.img}",  # Use dynamic URL
                        'symbol': crypto.symbol,                       
                        'current_price': round(today_close, 2),
                        'close_24h': round(yesterday_close, 2),
                        'price_change_percentage_24h': round(percentage_change, 2),
                        'total_volume': int(data['tick_volume'].iloc[-1]),  # Volume do MT5
                        'last_update': data.index[-1].strftime('%Y-%m-%d %H:%M:%S'),
                        'open_24h': round(data['open'].iloc[-1], 2),
                        'high_24h': round(data['high'].iloc[-1], 2),
                        'low_24h': round(data['low'].iloc[-1], 2),
                        'signal_4h': signal_4h,
                        'signal_1d': signal_1d,
                        'signal_1w': signal_1w
                    }
                    
                    result_data.append(ticker_info)
                
                except Exception as e:
                    logger.error(f"Erro ao processar {crypto.symbol}: {str(e)}")
                    continue

            # Desconecta do MT5 após processar todas as ações
            mt5.shutdown()

            if not result_data:
                return Response(
                    {"message": "Nenhum dado de mercado disponível"},
                    status=status.HTTP_404_NOT_FOUND
                )

            return Response(result_data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Erro ao processar a requisição: {str(e)}")
            mt5.shutdown()  # Garante desconexão em caso de erro
            return Response(
                {"error": f"Erro ao processar a requisição: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def post(self, request):
        serializer = AssetSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



class CryptoDetail(APIView):
    def get_object(self, pk):
        try:
            return Asset.objects.get(pk=pk)
        except Asset.DoesNotExist:
            return None

    def get(self, request, pk):
        crypto = self.get_object(pk)
        if crypto is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        serializer = AssetSerializer(crypto)
        return Response(serializer.data)

    def put(self, request, pk):
        crypto = self.get_object(pk)
        if crypto is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        serializer = AssetSerializer(crypto, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        crypto = self.get_object(pk)
        if crypto is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        crypto.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)



class RecommendationAPIView(APIView):
    def get(self, request, pk, asset):

        # Busca a conta MT5 ativa do usuário
        api = MT5API.objects.filter(Q(user_id=pk), Q(is_active=True)).last()
        
        if not api:
            return Response(
                {'error': 'Conta MT5 não encontrada ou inativa'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        """Fetch trading recommendations for all assets."""
        try:
            recommender = SignalRecommendationSystem(
                
                account=api.account,
                password=api.password,
                server=api.server,
                
            )            
            recommendations_df = recommender.generate_recommendations(asset_type=asset)
            recommender.shutdown()

            if 'error' in recommendations_df.columns or 'message' in recommendations_df.columns:
                return Response(
                    {"message": recommendations_df.iloc[0].to_dict()},
                    status=status.HTTP_200_OK
                )

            # Convert DataFrame to JSON-compatible format
            recommendations_df['signal_time'] = recommendations_df['signal_time'].astype(str)
            return Response(
                recommendations_df.to_dict(orient='records'),
                status=status.HTTP_200_OK
            )
        except Exception as e:
            logger.error(f"Error generating recommendations for {self.asset_type}: {str(e)}")
            return Response(
                {"error": f"Failed to generate recommendations for {self.asset_type}: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        





logger = logging.getLogger(__name__)

@contextmanager
def mt5_analyzer(account, password, server):
    analyzer = MT5DataAnalyzer(account, password, server)
    try:
        yield analyzer
    finally:
        analyzer.shutdown()

class SignalCheckView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        if str(request.user.id) != str(pk):
            return Response(
                {'status': 'error', 'message': 'Unauthorized access', 'data': {}},
                status=status.HTTP_403_FORBIDDEN
            )

        api = MT5API.objects.filter(user_id=pk, is_active=True).last()
        if not api:
            return Response(
                {'status': 'error', 'message': 'Conta MT5 não encontrada ou inativa', 'data': {}},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            with mt5_analyzer(api.account, api.password, api.server) as analyzer:
                assets = Asset.objects.filter(is_active=True)
                results = []
                timeframes = {k: getattr(mt5, v) for k, v in settings.TIMEFRAMES.items()}

                for asset in assets:
                    asset_signals = {}
                    for timeframe_name, timeframe_value in timeframes.items():
                        try:
                            if not hasattr(asset, f'signal_{timeframe_name}'):
                                logger.error(f"Asset missing signal_{timeframe_name} field")
                                continue
                            
                            df = analyzer.get_download_data(
                                symbol=asset.symbol,
                                timeframe=timeframe_value,
                                start_date=(datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d'),
                                num_bars=100
                            )
                            signals_df = analyzer.get_signals(df)
                            
                            if not signals_df.empty:
                                latest_signal = signals_df.iloc[-1]
                                signal_type = latest_signal['type']
                                signal_price = latest_signal['price']
                                
                                current_signal = getattr(asset, f'signal_{timeframe_name}')
                                if current_signal != signal_type:
                                    with transaction.atomic():
                                        setattr(asset, f'signal_{timeframe_name}', signal_type)
                                        recent_notification = Notification.objects.filter(
                                            symbol=asset.symbol,
                                            timeframe=timeframe_name,
                                            signal=signal_type,
                                            created_at__gte=timezone.now() - timedelta(hours=1)
                                        ).exists()
                                        if not recent_notification:
                                            notification = Notification.create_trading_notification(
                                                symbol=asset.symbol,
                                                name=asset.name,
                                                sector=asset.category,
                                                signal=signal_type,
                                                timeframe=timeframe_name,
                                                price=signal_price,
                                                image=asset.img.url if asset.img else None,
                                                recipient=request.user
                                            )
                                            asset_signals[f'signal_{timeframe_name}'] = {
                                                'signal': signal_type,
                                                'price': float(signal_price),
                                                'notification_created': True,
                                                'notification_id': notification.id
                                            }
                                        else:
                                            asset_signals[f'signal_{timeframe_name}'] = {
                                                'signal': signal_type,
                                                'price': float(signal_price),
                                                'notification_created': False
                                            }
                                        asset.save()
                                else:
                                    asset_signals[f'signal_{timeframe_name}'] = {
                                        'signal': signal_type,
                                        'price': float(signal_price),
                                        'notification_created': False
                                    }
                            else:
                                asset_signals[f'signal_{timeframe_name}'] = {
                                    'signal': None,
                                    'price': None,
                                    'notification_created': False
                                }
                        except Exception as e:
                            logger.error(f"Error processing {asset.symbol} for {timeframe_name}: {str(e)}")
                            asset_signals[f'signal_{timeframe_name}'] = {
                                'signal': None,
                                'price': None,
                                'notification_created': False,
                                'error': str(e)
                            }
                    
                    results.append({
                        'symbol': asset.symbol,
                        'name': asset.name,
                        'category': asset.category,
                        'signals': asset_signals
                    })

                return Response(
                    {'status': 'success', 'data': results},
                    status=status.HTTP_200_OK
                )

        except Exception as e:
            logger.error(f"Error in SignalCheckView for user {pk}: {str(e)}")
            return Response(
                {'status': 'error', 'message': str(e), 'data': {}},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )





class AtivoListCreateAPIView(APIView):
    def get(self, request):
        ativos = AtivoRecomendado.objects.all()
        serializer = AtivoRecomendadoSerializer(ativos, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = AtivoRecomendadoSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AtivoDetailAPIView(APIView):
    def get_object(self, pk):
        return get_object_or_404(AtivoRecomendado, symbol=pk)

    def get(self, request, pk):
        ativo = self.get_object(pk)
        serializer = AtivoRecomendadoSerializer(ativo)
        return Response(serializer.data)

    def put(self, request, pk):
        ativo = self.get_object(pk)
        serializer = AtivoRecomendadoSerializer(ativo, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        ativo = self.get_object(pk)
        ativo.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)