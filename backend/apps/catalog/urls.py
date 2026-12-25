from django.urls import path

from .views import LinkParseAPIView, ProductDetailAPIView, ProductListCreateAPIView

urlpatterns = [
    path("links/parse/", LinkParseAPIView.as_view(), name="parse-product-link"),
    path("products/", ProductListCreateAPIView.as_view(), name="product-list-create"),
    path("products/<int:pk>/", ProductDetailAPIView.as_view(), name="product-detail"),
]
