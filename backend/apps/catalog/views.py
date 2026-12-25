from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Product
from .serializers import ProductSerializer
from .services.link_parser import parse_product_link


class LinkParseAPIView(APIView):
    """Parse a pasted link/share text; only PDD ?ps= share codes read one redirect header."""

    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def post(self, request):
        parts = [
            item for item in (request.data.get("url"), request.data.get("share_text"))
            if isinstance(item, str) and item.strip()
        ]
        if not parts:
            return Response({"detail": "请提供 url 或 share_text。"}, status=status.HTTP_400_BAD_REQUEST)
        return Response(parse_product_link("\n".join(parts), allow_share_lookup=True).to_dict())


class ProductListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = ProductSerializer

    def get_queryset(self):
        return Product.objects.filter(owner=self.request.user).prefetch_related("variants")


class ProductDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ProductSerializer

    def get_queryset(self):
        return Product.objects.filter(owner=self.request.user).prefetch_related("variants")
