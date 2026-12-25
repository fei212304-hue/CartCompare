from django.shortcuts import get_object_or_404
from django.db import transaction
from decimal import Decimal
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ComparisonItem, ComparisonPromotion, ComparisonSession
from .serializers import (
    ComparisonItemCreateSerializer,
    ComparisonItemReadSerializer,
    ComparisonItemUpdateSerializer,
    ComparisonPromotionInputSerializer,
    ComparisonPromotionReadSerializer,
    ComparisonPromotionReplaceSerializer,
    CartOptimizationRequestSerializer,
    ComparisonSessionCreateSerializer,
    ComparisonSessionReadSerializer,
    ComparisonSessionUpdateSerializer,
)
from .services.price_engine import PriceCalculationError, calculate_price
from .services.cart_optimizer import CartOptimizationError, optimize_threshold_addons


def _money_str(value) -> str:
    return f"{Decimal(value):.2f}"


def _serialize_calculation(calculation: dict) -> dict:
    """Return money fields as fixed-scale strings, consistent with DRF serializers."""
    formatted = dict(calculation)
    for key in ("subtotal", "discount", "shipping", "other_fees", "total"):
        formatted[key] = _money_str(calculation[key])
    formatted["unit_cost"] = f"{Decimal(calculation['unit_cost']):.4f}"
    formatted["quantity_total"] = str(calculation["quantity_total"])
    formatted["applied_promotions"] = [
        {**promotion, "discount": _money_str(promotion["discount"])}
        for promotion in calculation["applied_promotions"]
    ]
    return formatted


class ComparisonCreateAPIView(generics.CreateAPIView):
    queryset = ComparisonSession.objects.all()
    serializer_class = ComparisonSessionCreateSerializer

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class ComparisonHistoryAPIView(generics.ListAPIView):
    serializer_class = ComparisonSessionReadSerializer

    def get_queryset(self):
        return ComparisonSession.objects.filter(owner=self.request.user).prefetch_related(
            "items__product_variant__product", "items__promotions"
        ).order_by("-created_at")[:50]


class ComparisonDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ComparisonSessionReadSerializer
    lookup_field = "id"

    def get_queryset(self):
        return ComparisonSession.objects.filter(owner=self.request.user).prefetch_related(
            "items", "items__promotions"
        )

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return ComparisonSessionUpdateSerializer
        return ComparisonSessionReadSerializer


class ComparisonItemCreateAPIView(APIView):
    def post(self, request, session_id):
        session = get_object_or_404(ComparisonSession, id=session_id, owner=request.user)
        serializer = ComparisonItemCreateSerializer(data=request.data, context={"session": session, "request": request})
        serializer.is_valid(raise_exception=True)
        item = serializer.save()
        session.save(update_fields=["updated_at"])
        return Response(ComparisonItemReadSerializer(item).data, status=status.HTTP_201_CREATED)


class ComparisonCalculateAPIView(APIView):
    def post(self, request, session_id):
        session = get_object_or_404(
            ComparisonSession.objects.prefetch_related("items__product_variant__product", "items__promotions"),
            id=session_id, owner=request.user,
        )
        items = list(session.items.all())
        if len(items) < 2:
            return Response(
                {"detail": "至少添加两个商品方案后才能比较。"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        results = []
        for item in items:
            try:
                promotion_inputs = [
                    {
                        "id": promotion.id,
                        "name": promotion.name,
                        "promotion_type": promotion.promotion_type,
                        "threshold": promotion.threshold,
                        "value": promotion.value,
                        "max_discount": promotion.max_discount,
                        "eligible": promotion.eligible,
                        "stackable": promotion.stackable,
                        "exclusive_group": promotion.exclusive_group,
                        "threshold_basis": promotion.threshold_basis,
                        "priority": promotion.priority,
                        "note": promotion.note,
                    }
                    for promotion in item.promotions.all()
                ]
                # Legacy single-promotion fields remain supported for old records and the first UI form.
                if item.promotion_type != "none":
                    promotion_inputs.append({
                        "id": None,
                        "name": "主优惠规则",
                        "promotion_type": item.promotion_type,
                        "threshold": item.promotion_threshold,
                        "value": item.promotion_value,
                        "max_discount": item.promotion_max_discount,
                        "eligible": item.promotion_eligible,
                        "stackable": False,
                        "exclusive_group": "legacy_primary",
                        "threshold_basis": "original_subtotal",
                        "priority": 10,
                        "note": item.promotion_note,
                    })
                calculation = calculate_price(
                    unit_price=item.unit_price,
                    purchase_quantity=item.purchase_quantity,
                    package_amount=item.package_amount_snapshot,
                    package_unit=item.package_unit_snapshot,
                    units_per_package=item.units_per_package_snapshot,
                    shipping_fee=item.shipping_fee,
                    free_shipping_threshold=item.free_shipping_threshold,
                    other_fees=item.other_fees,
                    promotion_type=item.promotion_type,
                    promotion_threshold=item.promotion_threshold,
                    promotion_value=item.promotion_value,
                    promotion_max_discount=item.promotion_max_discount,
                    promotion_eligible=item.promotion_eligible,
                    free_shipping_basis=item.free_shipping_basis,
                    promotions=promotion_inputs,
                )
            except PriceCalculationError as exc:
                return Response(
                    {"detail": f"商品方案 {item.id} 计算失败：{exc}"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            results.append({
                "item_id": item.id,
                "product_title": item.product_title_snapshot,
                "platform": item.platform_snapshot,
                "product_id": item.product_external_id_snapshot,
                "sku_id": item.sku_id_snapshot,
                "price_source": item.price_source,
                "price_confirmed": item.price_confirmed,
                **_serialize_calculation(calculation),
            })

        results.sort(key=lambda result: (result["total"], result["unit_cost"]))
        for index, result in enumerate(results, start=1):
            result["payment_rank"] = index
        lowest_unit = min(results, key=lambda result: result["unit_cost"])
        session.calculated_at = timezone.now()
        session.save(update_fields=["calculated_at", "updated_at"])

        return Response({
            "session_id": str(session.id),
            "name": session.name,
            "currency": "CNY",
            "ranking_policy": "按预计支付金额升序；单位成本单独标注最低方案。",
            "lowest_payment_item_id": results[0]["item_id"],
            "lowest_unit_cost_item_id": lowest_unit["item_id"],
            "results": results,
            "disclaimer": "结果基于用户录入或已授权数据源的信息估算；最终金额以平台结算页为准。",
        })


class ComparisonItemPromotionsAPIView(APIView):
    """Read or replace extra coupon rules attached to an owned comparison item."""

    def get_object(self, request, pk):
        return get_object_or_404(
            ComparisonItem.objects.select_related("session").prefetch_related("promotions"),
            pk=pk, session__owner=request.user,
        )

    def get(self, request, pk):
        item = self.get_object(request, pk)
        return Response(ComparisonPromotionReadSerializer(item.promotions.all(), many=True).data)

    @transaction.atomic
    def put(self, request, pk):
        item = self.get_object(request, pk)
        serializer = ComparisonPromotionReplaceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        rows = serializer.validated_data["promotions"]
        # Validate the full set before replacing the previous coupon list.
        item.promotions.all().delete()
        created = [ComparisonPromotion(item=item, **row) for row in rows]
        ComparisonPromotion.objects.bulk_create(created)
        return Response(ComparisonPromotionReadSerializer(item.promotions.all(), many=True).data)


class ComparisonCartOptimizationAPIView(APIView):
    """Suggest add-ons using only products explicitly supplied by the user."""

    def post(self, request, session_id):
        session = get_object_or_404(ComparisonSession, id=session_id, owner=request.user)
        serializer = CartOptimizationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        item = get_object_or_404(ComparisonItem, id=data["item_id"], session=session)
        supplied_subtotal = data.get("base_subtotal")
        base_subtotal = supplied_subtotal if supplied_subtotal is not None else (item.unit_price * item.purchase_quantity).quantize(Decimal("0.01"))
        try:
            result = optimize_threshold_addons(
                base_subtotal=base_subtotal,
                threshold=data["threshold"],
                threshold_discount=data["threshold_discount"],
                candidates=data["candidates"],
                max_additional_spend=data["max_additional_spend"],
                promotion_eligible=data["promotion_eligible"],
            )
        except CartOptimizationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({
            "session_id": str(session.id),
            "item_id": item.id,
            "product_title": item.product_title_snapshot,
            "base_subtotal": f"{base_subtotal:.2f}",
            "threshold": f"{data['threshold']:.2f}",
            "threshold_discount": f"{data['threshold_discount']:.2f}",
            "currency": "CNY",
            **result,
        })


class ComparisonItemUpdateAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ComparisonItemUpdateSerializer

    def get_queryset(self):
        return ComparisonItem.objects.select_related("session", "product_variant__product").filter(
            session__owner=self.request.user
        )

    def perform_update(self, serializer):
        item = serializer.save()
        item.session.save(update_fields=["updated_at"])
