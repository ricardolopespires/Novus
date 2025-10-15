from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import TradingOperation
from .serializers import TradingOperationSerializer

class TradingOperationList(APIView):
    def get(self, request):
        """List all trading operations, ordered by date (newest first)."""
        operations = TradingOperation.objects.all().order_by('-date')
        serializer = TradingOperationSerializer(operations, many=True)
        return Response(serializer.data)

    def post(self, request):
        """Create a new trading operation."""
        serializer = TradingOperationSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class TradingOperationDetail(APIView):
    def get_object(self, pk):
        """Helper method to get a trading operation by ID."""
        try:
            return TradingOperation.objects.get(pk=pk)
        except TradingOperation.DoesNotExist:
            return None

    def get(self, request, pk):
        """Retrieve a specific trading operation by ID."""
        operation = self.get_object(pk)
        if operation is None:
            return Response({'error': 'Trading operation not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = TradingOperationSerializer(operation)
        return Response(serializer.data)

    def put(self, request, pk):
        """Update a specific trading operation by ID."""
        operation = self.get_object(pk)
        if operation is None:
            return Response({'error': 'Trading operation not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = TradingOperationSerializer(operation, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        """Delete a specific trading operation by ID."""
        operation = self.get_object(pk)
        if operation is None:
            return Response({'error': 'Trading operation not found'}, status=status.HTTP_404_NOT_FOUND)
        operation.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)