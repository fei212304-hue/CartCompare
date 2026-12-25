from django.urls import path

from .views import (
    ComparisonCalculateAPIView,
    ComparisonCreateAPIView,
    ComparisonDetailAPIView,
    ComparisonHistoryAPIView,
    ComparisonItemCreateAPIView,
    ComparisonItemUpdateAPIView,
    ComparisonItemPromotionsAPIView,
    ComparisonCartOptimizationAPIView,
)

urlpatterns = [
    path("comparisons/", ComparisonCreateAPIView.as_view(), name="comparison-create"),
    path("comparisons/history/", ComparisonHistoryAPIView.as_view(), name="comparison-history"),
    path("comparisons/<uuid:session_id>/items/", ComparisonItemCreateAPIView.as_view(), name="comparison-item-create"),
    path("comparison-items/<int:pk>/", ComparisonItemUpdateAPIView.as_view(), name="comparison-item-detail"),
    path("comparison-items/<int:pk>/promotions/", ComparisonItemPromotionsAPIView.as_view(), name="comparison-item-promotions"),
    path("comparisons/<uuid:session_id>/calculate/", ComparisonCalculateAPIView.as_view(), name="comparison-calculate"),
    path("comparisons/<uuid:session_id>/cart-optimization/", ComparisonCartOptimizationAPIView.as_view(), name="comparison-cart-optimization"),
    path("comparisons/<uuid:id>/", ComparisonDetailAPIView.as_view(), name="comparison-detail"),
]
