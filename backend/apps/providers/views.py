import os

from django.utils import timezone
from rest_framework import status
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.services.link_parser import parse_product_link
from .services.taobao import TaobaoApiError, TaobaoItemDetailClient


def _taobao_configured():
    return bool(os.getenv("TAOBAO_APP_KEY") and os.getenv("TAOBAO_APP_SECRET"))


class ProviderStatusAPIView(APIView):
    """Expose integration status without making external platform calls."""

    def get(self, request):
        taobao_enabled = os.getenv("TAOBAO_API_ENABLED", "false").lower() == "true"
        credentials = _taobao_configured()
        providers = {
            "taobao": {
                "display_name": "淘宝 / 天猫",
                "credentials_configured": credentials,
                "adapter_implemented": True,
                "enabled": taobao_enabled and credentials,
                "status": "ready" if taobao_enabled and credentials else ("disabled" if credentials else "needs_credentials"),
                "note": "已实现 taobao.item.detail.get 客户端；需在服务端配置 AppKey/AppSecret，并显式启用。接口返回内容不等于用户最终结算价。",
                "developer_url": "https://open.taobao.com/",
            },
            "jd": {
                "display_name": "京东",
                "credentials_configured": bool(os.getenv("JD_APP_KEY") and os.getenv("JD_APP_SECRET")),
                "adapter_implemented": False,
                "enabled": False,
                "status": "adapter_pending",
                "note": "京东商家开放平台与京东联盟是不同接入路径；需确认应用类型、资质和接口权限。",
                "developer_url": "https://open.jd.com/",
                "union_url": "https://union.jd.com/openplatform",
            },
            "pdd": {
                "display_name": "拼多多",
                "credentials_configured": bool(os.getenv("PDD_CLIENT_ID") and os.getenv("PDD_CLIENT_SECRET")),
                "adapter_implemented": False,
                "enabled": False,
                "status": "adapter_pending",
                "note": "需核对应用类型、资质及多多进宝商品详情接口的申请资格；当前没有自动请求。",
                "developer_url": "https://open.pinduoduo.com/",
            },
        }
        live_fetch_enabled = taobao_enabled and credentials
        return Response({
            "live_fetch_enabled": live_fetch_enabled,
            "message": "只有已启用且配置凭证的官方适配器才允许发起请求。其他平台继续使用链接识别与用户确认。",
            "providers": providers,
        })


class TaobaoItemLookupAPIView(APIView):
    """Fetch public item detail through the official TOP API; never scrape URLs."""
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "provider_lookup"

    def post(self, request):
        if os.getenv("TAOBAO_API_ENABLED", "false").lower() != "true":
            return Response(
                {"detail": "淘宝官方 API 适配器尚未启用。请先配置凭证并显式设置 TAOBAO_API_ENABLED=true。"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        if not _taobao_configured():
            return Response({"detail": "服务端尚未配置淘宝 AppKey/AppSecret。"}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        raw_input = request.data.get("url") or request.data.get("share_text") or ""
        if not isinstance(raw_input, str) or not raw_input.strip():
            return Response({"detail": "请提供有效的淘宝/天猫商品链接。"}, status=status.HTTP_400_BAD_REQUEST)
        parsed = parse_product_link(raw_input)
        if parsed.status != "parsed" or parsed.platform not in {"taobao", "tmall"}:
            return Response(
                {"detail": parsed.message or "请输入支持的淘宝/天猫商品详情链接。", "parse": parsed.to_dict()},
                status=status.HTTP_400_BAD_REQUEST,
            )

        client = TaobaoItemDetailClient(
            os.environ["TAOBAO_APP_KEY"],
            os.environ["TAOBAO_APP_SECRET"],
        )
        try:
            payload = client.fetch_item_detail(parsed.product_id)
        except TaobaoApiError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        return Response({
            "platform": parsed.platform,
            "product_id": parsed.product_id,
            "data_source": "official_api",
            "fetched_at": timezone.now().isoformat(),
            "price_confirmed": False,
            "message": "已通过淘宝开放平台接口取得商品详情数据。请核对 SKU、地区、促销资格及平台最终结算页金额后再用于比较。",
            "data": payload.get("data", payload) if isinstance(payload, dict) else payload,
        })
