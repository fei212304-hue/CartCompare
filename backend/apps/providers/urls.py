from django.urls import path
from .views import ProviderStatusAPIView, TaobaoItemLookupAPIView

urlpatterns = [
    path("providers/status/", ProviderStatusAPIView.as_view(), name="provider-status"),
    path("providers/taobao/item-lookup/", TaobaoItemLookupAPIView.as_view(), name="taobao-item-lookup"),
]
