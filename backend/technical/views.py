from django.db.models import Avg, Count, Min, Sum, Q
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import TrendFollowers
from .serializers import TrendFollowersSerializer
from django.shortcuts import get_object_or_404

class TrendFollowersListCreateAPIView(APIView):
    """
    GET: Lista todos os TrendFollowers
    POST: Cria um novo TrendFollower
    """
    def get(self, request):
        queryset = TrendFollowers.objects.all()
        serializer = TrendFollowersSerializer(queryset, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = TrendFollowersSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()  # Isso chama o save() do model que já atualiza o campo `days`
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TrendFollowersDetailAPIView(APIView):
    """
    GET: Recupera um TrendFollower pelo ID
    PUT: Atualiza um TrendFollower pelo ID
    DELETE: Remove um TrendFollower pelo ID
    """
    def get_object(self, pk):
        return get_object_or_404(TrendFollowers, symbol=pk)

    def get(self, request, pk):
        trend = self.get_object(pk)
        serializer = TrendFollowersSerializer(trend)
        return Response(serializer.data)

    def put(self, request, pk):
        trend = self.get_object(pk)
        serializer = TrendFollowersSerializer(trend, data=request.data)
        if serializer.is_valid():
            serializer.save()  # Vai atualizar o `days` corretamente
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def patch(self, request, pk):
        trend = self.get_object(pk)
        serializer = TrendFollowersSerializer(trend, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()  # Vai atualizar o `days` corretamente
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        trend = self.get_object(pk)
        trend.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class TrendFollowersByTimeframeAPIView(APIView):
    """
    GET: Recupera um TrendFollower pelo ID e timeframe
    """
    def get(self, request, pk, timeframe):
        # Correct the filter syntax
        trend = TrendFollowers.objects.filter(symbol=pk, timeframe=timeframe)
        
        # If you expect to get a single object and not a queryset, you can use .first() or .get()
        # trend = TrendFollowers.objects.filter(symbol=pk, timeframe=timeframe).first()
        
        # Serialize the result
        serializer = TrendFollowersSerializer(trend, many=True)  # Use 'many=True' because the filter returns a queryset
        
        return Response(serializer.data)
    
    def patch(self, request, pk, timeframe):
        trend = get_object_or_404(TrendFollowers, symbol=pk, timeframe=timeframe)
        serializer = TrendFollowersSerializer(trend, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()  # Vai atualizar o `days` corretamente
            return Response(serializer.data, status = status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    



class SignalCheckView(APIView):
    def get(self, request, pk):
        # Correct the filter syntax
        timeframe4h = TrendFollowers.objects.filter(symbol=pk, timeframe="4h")
        timeframe1d = TrendFollowers.objects.filter(symbol=pk, timeframe="1d")
        timeframe1w = TrendFollowers.objects.filter(symbol=pk, timeframe="1w")


        return Response({
            "time4h": TrendFollowersSerializer(timeframe4h, many=True).data,    
            "time1d": TrendFollowersSerializer(timeframe1d, many=True).data,
            "time1w": TrendFollowersSerializer(timeframe1w, many=True).data,
        })
 
 