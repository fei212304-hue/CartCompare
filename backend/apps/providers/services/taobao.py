"""Minimal Taobao TOP API client for the official item-detail endpoint.

This client only calls the fixed Taobao Open Platform endpoint. It never opens
user-supplied URLs, follows storefront links, uses cookies, or performs scraping.
Credentials must be provided by the operator through environment variables.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo


TAOBAO_ENDPOINT = "https://eco.taobao.com/router/rest"
ITEM_DETAIL_METHOD = "taobao.item.detail.get"
ITEM_DETAIL_FIELDS = "item,price,delivery,skuBase,skuCore,trade,feature,props"
ITEM_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,100}$")


class TaobaoApiError(RuntimeError):
    """Raised when the official Taobao TOP API returns an error or fails."""


def create_top_md5_signature(params: dict[str, str], app_secret: str) -> str:
    """Create the TOP MD5 signature as documented by Taobao Open Platform.

    `sign` itself must not be present in params. Parameter values are converted
    to strings and sorted by key before concatenation.
    """
    if not app_secret:
        raise ValueError("Taobao AppSecret is required.")
    pairs = sorted((str(key), str(value)) for key, value in params.items() if key != "sign")
    source = app_secret + "".join(key + value for key, value in pairs) + app_secret
    return hashlib.md5(source.encode("utf-8")).hexdigest().upper()


def _decode_data(value):
    """TOP may return `data` as a JSON object or a JSON-encoded string."""
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return {"unparsed_data": value}
    return value


class TaobaoItemDetailClient:
    """Call `taobao.item.detail.get` using AppKey/AppSecret only.

    The method is documented as a free API that does not require an end-user
    session. An application AppKey and AppSecret are still required.
    """

    def __init__(self, app_key: str, app_secret: str, *, timeout: float = 8.0, opener=None):
        if not app_key or not app_secret:
            raise ValueError("Taobao AppKey and AppSecret are required.")
        self.app_key = app_key
        self.app_secret = app_secret
        self.timeout = timeout
        self.opener = opener or urlopen

    def build_params(self, item_id: str, *, now: datetime | None = None) -> dict[str, str]:
        if not ITEM_ID_RE.fullmatch(str(item_id or "")):
            raise ValueError("Invalid Taobao item_id.")
        timestamp = (now or datetime.now(ZoneInfo("Asia/Shanghai"))).strftime("%Y-%m-%d %H:%M:%S")
        params = {
            "method": ITEM_DETAIL_METHOD,
            "app_key": self.app_key,
            "timestamp": timestamp,
            "format": "json",
            "v": "2.0",
            "sign_method": "md5",
            "simplify": "true",
            "item_id": str(item_id),
            "fields": ITEM_DETAIL_FIELDS,
        }
        params["sign"] = create_top_md5_signature(params, self.app_secret)
        return params

    def fetch_item_detail(self, item_id: str, *, now: datetime | None = None) -> dict:
        params = self.build_params(item_id, now=now)
        body = urlencode(params).encode("utf-8")
        request = Request(
            TAOBAO_ENDPOINT,
            data=body,
            headers={"Content-Type": "application/x-www-form-urlencoded;charset=utf-8"},
            method="POST",
        )
        try:
            with self.opener(request, timeout=self.timeout) as response:
                status = getattr(response, "status", 200)
                response_body = response.read(2_000_001)
                if len(response_body) > 2_000_000:
                    raise TaobaoApiError("Taobao API response exceeded the 2 MB safety limit.")
        except HTTPError as exc:
            raise TaobaoApiError(f"Taobao API HTTP error: {exc.code}") from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise TaobaoApiError("Taobao API request failed or timed out.") from exc

        if status < 200 or status >= 300:
            raise TaobaoApiError(f"Taobao API HTTP error: {status}")
        try:
            payload = json.loads(response_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise TaobaoApiError("Taobao API returned invalid JSON.") from exc

        error = payload.get("error_response") if isinstance(payload, dict) else None
        if error:
            # Do not log or expose AppSecret/signature; return safe API message only.
            error_code = error.get("code", "unknown")
            error_message = error.get("msg", "API error")
            sub_code = error.get("sub_code")
            suffix = f" ({sub_code})" if sub_code else ""
            raise TaobaoApiError(f"Taobao API error {error_code}: {error_message}{suffix}")

        result = payload.get("item_detail_get_response", payload) if isinstance(payload, dict) else payload
        if isinstance(result, dict) and "data" in result:
            result = {**result, "data": _decode_data(result["data"])}
        return result
