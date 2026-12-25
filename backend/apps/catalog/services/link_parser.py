"""Safe, non-networking URL parser for supported China e-commerce links.

This module NEVER opens a URL, follows redirects, requests a page, uses cookies,
or attempts to bypass platform controls. It only inspects the URL string supplied
by the user. Short links are deliberately returned as needs_resolution.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from urllib.parse import parse_qs, urlsplit

URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
TRAILING_PUNCTUATION = "，。；;、!?！？)]}）】>\"'"


@dataclass(frozen=True)
class LinkParseResult:
    status: str
    platform: str | None = None
    product_id: str | None = None
    sku_id: str | None = None
    canonical_url: str | None = None
    message: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _extract_url(value: str) -> str | None:
    match = URL_RE.search(value or "")
    if not match:
        return None
    return match.group(0).rstrip(TRAILING_PUNCTUATION)


def _is_domain(host: str, domain: str) -> bool:
    return host == domain or host.endswith("." + domain)


def parse_product_link(value: str) -> LinkParseResult:
    """Parse a Taobao/Tmall/JD/PDD URL without making network requests."""
    raw_url = _extract_url(value)
    if not raw_url:
        return LinkParseResult("invalid", message="未发现 http/https 商品链接。")

    try:
        parts = urlsplit(raw_url)
        host = (parts.hostname or "").lower().rstrip(".")
        # Reject credentials and non-standard ports; a product URL does not need either.
        if parts.username or parts.password or parts.port not in (None, 80, 443):
            return LinkParseResult("invalid", message="链接包含不支持的用户信息或端口。")
    except ValueError:
        return LinkParseResult("invalid", message="链接格式不正确。")

    if parts.scheme.lower() not in {"http", "https"} or not host:
        return LinkParseResult("invalid", message="仅支持标准 http/https 链接。")

    query = parse_qs(parts.query)
    path = parts.path or "/"

    # Short-link hosts are identified but never followed by this service.
    short_hosts = {"m.tb.cn", "s.click.taobao.com", "u.jd.com", "3.cn", "p.pinduoduo.com"}
    if host in short_hosts:
        platform = "taobao" if "taobao" in host or host == "m.tb.cn" else (
            "jd" if host in {"u.jd.com", "3.cn"} else "pdd"
        )
        return LinkParseResult(
            "needs_resolution", platform=platform, canonical_url=raw_url,
            message="识别到平台短链接；为避免未经授权的跳转解析，请复制最终商品详情链接。",
        )

    platform = None
    product_id = None
    sku_id = None

    if _is_domain(host, "taobao.com"):
        platform = "taobao"
        product_id = (query.get("id") or [None])[0]
    elif _is_domain(host, "tmall.com") or _is_domain(host, "tmall.hk"):
        platform = "tmall"
        product_id = (query.get("id") or [None])[0]
    elif _is_domain(host, "jd.com"):
        platform = "jd"
        sku_id = (query.get("sku") or [None])[0]
        match = re.search(r"/(\d+)\.html(?:$|/)", path, re.IGNORECASE)
        product_id = sku_id or (match.group(1) if match else None)
        sku_id = sku_id or product_id
    elif _is_domain(host, "yangkeduo.com") or _is_domain(host, "pinduoduo.com") or _is_domain(host, "pdd.com"):
        platform = "pdd"
        product_id = (query.get("goods_id") or query.get("goodsId") or [None])[0]
    else:
        return LinkParseResult("unsupported", canonical_url=raw_url, message="暂不支持该商品链接域名。")

    if product_id and not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", str(product_id)):
        return LinkParseResult("invalid", platform=platform, message="商品编号格式不符合预期。")

    if not product_id:
        return LinkParseResult(
            "needs_confirmation", platform=platform, canonical_url=raw_url,
            message="已识别平台，但未能从链接中提取商品编号；请手动补充商品信息。",
        )

    return LinkParseResult(
        "parsed", platform=platform, product_id=str(product_id), sku_id=str(sku_id) if sku_id else None,
        canonical_url=raw_url,
        message="已识别平台和商品编号；商品名称、SKU、价格仍需用户确认或由授权数据源补全。",
    )
