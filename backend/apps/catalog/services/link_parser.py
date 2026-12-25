"""Safe, non-networking URL parser for supported China e-commerce links.

This module NEVER opens a URL, follows redirects, requests a page, uses cookies,
or attempts to bypass platform controls. It only inspects the text supplied by
the user: the URL gives platform and item id; optional title/price hints are
extracted from the surrounding share text (for example 「商品名」 and ¥89.90) and
are always presented as suggestions for the user to confirm.
Short links are deliberately returned as needs_resolution.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
from urllib.parse import parse_qs, urlsplit

URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
TRAILING_PUNCTUATION = "，。；;、!?！？)]}）】>\"'"
QUOTED_TITLE_RE = re.compile(r"[「『]([^」』\r\n]{2,120})[」』]|“([^”\r\n]{2,120})”")
LABELED_TITLE_RE = re.compile(r"(?:商品名称|商品标题|标题|品名)\s*[:：]\s*([^\r\n]{2,120})")
PRICE_AMOUNT = r"(\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)"
PRICE_CONTEXT_RE = re.compile(
    r"(?:预估到手价|到手价|券后价?|券后|活动价|现价|售价|价格|京东价|淘宝价|拼单价|秒杀价)"
    r"\s*[:：]?\s*[¥￥]?\s*" + PRICE_AMOUNT
)
PRICE_SYMBOL_RE = re.compile(r"(?<![满减省])[¥￥]\s*" + PRICE_AMOUNT)
TITLE_NOISE = {
    "淘宝", "天猫", "京东", "拼多多", "手机淘宝", "淘宝网", "天猫商城", "京东商城", "拼多多商城",
    "复制", "打开", "点击打开", "点击链接", "点击链接直接打开", "立即购买", "领券", "分享",
}


@dataclass(frozen=True)
class LinkParseResult:
    status: str
    platform: str | None = None
    product_id: str | None = None
    sku_id: str | None = None
    canonical_url: str | None = None
    message: str = ""
    title_hint: str | None = None
    price_hint: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def _extract_url(value: str) -> str | None:
    match = URL_RE.search(value or "")
    if not match:
        return None
    return match.group(0).rstrip(TRAILING_PUNCTUATION)


def _clean_title(value: str) -> str | None:
    text = re.sub(r"\s+", " ", (value or "").strip())
    text = text.strip(" \t\r\n\"'“”「」『』，。；;、!?！？:：")
    if len(text) < 2 or len(text) > 120:
        return None
    if "http://" in text.lower() or "https://" in text.lower():
        return None
    if text in TITLE_NOISE or not re.search(r"[\u4e00-\u9fffA-Za-z]", text):
        return None
    return text


def extract_share_hints(value: str) -> tuple[str | None, str | None]:
    """Extract optional title/price hints from pasted share text (no network access)."""
    text = value or ""
    titles = []
    for match in QUOTED_TITLE_RE.finditer(text):
        candidate = _clean_title(match.group(1) or match.group(2) or "")
        if candidate:
            titles.append(candidate)
    if not titles:
        match = LABELED_TITLE_RE.search(text)
        if match:
            candidate = _clean_title(match.group(1))
            if candidate:
                titles.append(candidate)
    title_hint = max(titles, key=len) if titles else None

    price_hint = None
    for pattern in (PRICE_CONTEXT_RE, PRICE_SYMBOL_RE):
        for match in pattern.finditer(text):
            try:
                amount = Decimal(match.group(1).replace(",", ""))
            except (InvalidOperation, ValueError):
                continue
            if Decimal("0") < amount < Decimal("10000000"):
                price_hint = str(amount.quantize(Decimal("0.01")))
                break
        if price_hint:
            break
    return title_hint, price_hint


def _is_domain(host: str, domain: str) -> bool:
    return host == domain or host.endswith("." + domain)


def parse_product_link(value: str) -> LinkParseResult:
    """Parse a Taobao/Tmall/JD/PDD URL without making network requests."""
    raw_url = _extract_url(value)
    if not raw_url:
        return LinkParseResult("invalid", message="未发现 http/https 商品链接。")
    title_hint, price_hint = extract_share_hints(value)
    hints = {"title_hint": title_hint, "price_hint": price_hint}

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
            **hints,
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
        return LinkParseResult(
            "unsupported", canonical_url=raw_url, message="暂不支持该商品链接域名。", **hints
        )

    if product_id and not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", str(product_id)):
        return LinkParseResult("invalid", platform=platform, message="商品编号格式不符合预期。")

    if not product_id:
        return LinkParseResult(
            "needs_confirmation", platform=platform, canonical_url=raw_url,
            message="已识别平台，但未能从链接中提取商品编号；请手动补充商品信息。",
            **hints,
        )

    return LinkParseResult(
        "parsed", platform=platform, product_id=str(product_id), sku_id=str(sku_id) if sku_id else None,
        canonical_url=raw_url,
        message="已识别平台和商品编号；商品名称、SKU、价格仍需用户确认或由授权数据源补全。",
        **hints,
    )
