from rest_framework.views import APIView
from rest_framework.response import Response

__all__ = ["OrderView"]


class OrderView(APIView):
    """Stub for Order endpoints."""

    def get(self, request):
        return Response({"message": "orders endpoint"}) 