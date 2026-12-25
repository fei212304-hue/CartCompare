import json
from datetime import datetime
from unittest import TestCase
from unittest.mock import Mock
from zoneinfo import ZoneInfo

from .services.taobao import (
    ITEM_DETAIL_METHOD,
    TAOBAO_ENDPOINT,
    TaobaoApiError,
    TaobaoItemDetailClient,
    create_top_md5_signature,
)


class TaobaoSignatureTests(TestCase):
    def test_signature_is_stable_and_uppercase(self):
        params = {"app_key": "123", "method": "taobao.item.detail.get", "item_id": "456"}
        first = create_top_md5_signature(params, "secret")
        second = create_top_md5_signature(dict(reversed(list(params.items()))), "secret")
        self.assertEqual(first, second)
        self.assertEqual(first, first.upper())
        self.assertEqual(len(first), 32)

    def test_sign_parameter_is_ignored(self):
        params = {"app_key": "123", "item_id": "456", "sign": "old"}
        without_sign = {"app_key": "123", "item_id": "456"}
        self.assertEqual(
            create_top_md5_signature(params, "secret"),
            create_top_md5_signature(without_sign, "secret"),
        )


class FakeResponse:
    def __init__(self, payload, status=200):
        self.payload = json.dumps(payload).encode("utf-8")
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, size=-1):
        return self.payload if size < 0 else self.payload[:size]


class TaobaoClientTests(TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 24, 12, 30, 0, tzinfo=ZoneInfo("Asia/Shanghai"))

    def test_build_params_uses_official_method_and_fixed_fields(self):
        client = TaobaoItemDetailClient("app-key", "app-secret")
        params = client.build_params("543185214071", now=self.now)
        self.assertEqual(params["method"], ITEM_DETAIL_METHOD)
        self.assertEqual(params["timestamp"], "2026-12-24 12:30:00")
        self.assertEqual(params["item_id"], "543185214071")
        self.assertIn("skuCore", params["fields"])
        self.assertEqual(len(params["sign"]), 32)

    def test_rejects_bad_item_id(self):
        client = TaobaoItemDetailClient("app-key", "app-secret")
        with self.assertRaises(ValueError):
            client.build_params("https://evil.example/item?id=1", now=self.now)

    def test_fetch_posts_only_to_fixed_official_endpoint(self):
        fake_opener = Mock(return_value=FakeResponse({
            "item_detail_get_response": {"data": "{\"title\":\"sample\"}"}
        }))
        client = TaobaoItemDetailClient("app-key", "app-secret", opener=fake_opener)
        result = client.fetch_item_detail("12345", now=self.now)
        request = fake_opener.call_args.args[0]
        self.assertEqual(request.full_url, TAOBAO_ENDPOINT)
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(result["data"], {"title": "sample"})
        self.assertEqual(fake_opener.call_args.kwargs["timeout"], 8.0)

    def test_rejects_oversized_response(self):
        class OversizedResponse(FakeResponse):
            def read(self, size=-1):
                return b"x" * (2_000_001 if size > 0 else 2_000_001)

        fake_opener = Mock(return_value=OversizedResponse({}))
        client = TaobaoItemDetailClient("app-key", "app-secret", opener=fake_opener)
        with self.assertRaises(TaobaoApiError):
            client.fetch_item_detail("12345", now=self.now)

    def test_api_error_is_reported_without_secrets(self):
        fake_opener = Mock(return_value=FakeResponse({
            "error_response": {"code": 50, "msg": "Remote service error", "sub_code": "isv.invalid-parameter"}
        }))
        client = TaobaoItemDetailClient("app-key", "do-not-leak-secret", opener=fake_opener)
        with self.assertRaises(TaobaoApiError) as context:
            client.fetch_item_detail("12345", now=self.now)
        self.assertIn("isv.invalid-parameter", str(context.exception))
        self.assertNotIn("do-not-leak-secret", str(context.exception))
