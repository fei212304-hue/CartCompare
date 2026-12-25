import unittest
from unittest import mock

from apps.catalog.services.link_parser import lookup_pdd_share_goods_id, parse_product_link


class LinkParserTests(unittest.TestCase):
    def test_taobao_item_id(self):
        result = parse_product_link("https://item.taobao.com/item.htm?id=123456789")
        self.assertEqual(result.status, "parsed")
        self.assertEqual(result.platform, "taobao")
        self.assertEqual(result.product_id, "123456789")

    def test_tmall_item_id(self):
        result = parse_product_link("https://detail.tmall.com/item.htm?id=234567890")
        self.assertEqual(result.platform, "tmall")
        self.assertEqual(result.product_id, "234567890")

    def test_jd_sku_id(self):
        result = parse_product_link("https://item.jd.com/100012345678.html")
        self.assertEqual(result.platform, "jd")
        self.assertEqual(result.product_id, "100012345678")
        self.assertEqual(result.sku_id, "100012345678")

    def test_pdd_goods_id(self):
        result = parse_product_link("https://mobile.yangkeduo.com/goods.html?goods_id=998877")
        self.assertEqual(result.platform, "pdd")
        self.assertEqual(result.product_id, "998877")

    def test_short_link_is_not_followed(self):
        result = parse_product_link("https://m.tb.cn/h.abc123")
        self.assertEqual(result.status, "needs_resolution")
        self.assertIn("短链接", result.message)

    def test_host_spoof_is_rejected(self):
        result = parse_product_link("https://taobao.com.evil.example/item.htm?id=123")
        self.assertEqual(result.status, "unsupported")

    def test_share_text_extracts_url(self):
        result = parse_product_link("复制这条信息，打开淘宝：https://item.taobao.com/item.htm?id=12345 领券")
        self.assertEqual(result.product_id, "12345")

    def test_share_text_extracts_title_and_price_for_short_link(self):
        result = parse_product_link(
            "【淘宝】https://m.tb.cn/h.abc123 CZ0001 「三只松鼠每日坚果 750g/30袋」 到手价¥89.90 点击链接直接打开"
        )
        self.assertEqual(result.status, "needs_resolution")
        self.assertEqual(result.platform, "taobao")
        self.assertEqual(result.title_hint, "三只松鼠每日坚果 750g/30袋")
        self.assertEqual(result.price_hint, "89.90")

    def test_jd_share_text_extracts_title_and_contextual_price(self):
        result = parse_product_link(
            "【京东】https://item.jd.com/100012345678.html 「Apple iPhone 15 128G 黑色」 京东价￥5,999"
        )
        self.assertEqual(result.status, "parsed")
        self.assertEqual(result.title_hint, "Apple iPhone 15 128G 黑色")
        self.assertEqual(result.price_hint, "5999.00")

    def test_plain_link_has_no_hints(self):
        result = parse_product_link("https://item.jd.com/100012345678.html")
        self.assertIsNone(result.title_hint)
        self.assertIsNone(result.price_hint)

    def test_labeled_title_and_threshold_price_is_not_a_price_hint(self):
        result = parse_product_link(
            "商品名称：维达抽纸 3层100抽\nhttps://item.taobao.com/item.htm?id=123456 满¥300减50"
        )
        self.assertEqual(result.title_hint, "维达抽纸 3层100抽")
        self.assertIsNone(result.price_hint)

    def test_missing_url_is_invalid(self):
        self.assertEqual(parse_product_link("没有链接").status, "invalid")

    def test_pdd_share_code_is_not_fetched_by_default(self):
        with mock.patch("apps.catalog.services.link_parser.lookup_pdd_share_goods_id") as lookup:
            result = parse_product_link("https://mobile.yangkeduo.com/goods2.html?ps=Halg5e0hcS")
        lookup.assert_not_called()
        self.assertEqual(result.status, "needs_confirmation")
        self.assertEqual(result.platform, "pdd")

    def test_pdd_share_code_resolves_goods_id_when_enabled(self):
        url = "https://mobile.yangkeduo.com/goods2.html?ps=Halg5e0hcS"
        with mock.patch(
            "apps.catalog.services.link_parser.lookup_pdd_share_goods_id",
            return_value="1043774606306",
        ) as lookup:
            result = parse_product_link(url, allow_share_lookup=True)
        lookup.assert_called_once_with(url)
        self.assertEqual(result.status, "parsed")
        self.assertEqual(result.platform, "pdd")
        self.assertEqual(result.product_id, "1043774606306")
        self.assertIn("分享码", result.message)

    def test_pdd_share_code_failure_falls_back_to_needs_confirmation(self):
        with mock.patch(
            "apps.catalog.services.link_parser.lookup_pdd_share_goods_id", return_value=None
        ):
            result = parse_product_link(
                "https://mobile.yangkeduo.com/goods2.html?ps=Halg5e0hcS", allow_share_lookup=True
            )
        self.assertEqual(result.status, "needs_confirmation")
        self.assertIn("分享码", result.message)

    def test_pdd_share_lookup_only_runs_for_ps_links_without_goods_id(self):
        for url in (
            "https://mobile.yangkeduo.com/goods2.html?goods_id=998877",
            "https://item.taobao.com/item.htm?id=123456789",
            "https://example.com/goods2.html?ps=Halg5e0hcS",
            "https://mobile.yangkeduo.com/other?ps=Halg5e0hcS",
        ):
            with mock.patch("apps.catalog.services.link_parser.lookup_pdd_share_goods_id") as lookup:
                parse_product_link(url, allow_share_lookup=True)
            lookup.assert_not_called()

    def test_pdd_share_lookup_rejects_non_pdd_and_http_without_network(self):
        self.assertIsNone(lookup_pdd_share_goods_id("http://mobile.yangkeduo.com/goods2.html?ps=abc"))
        self.assertIsNone(lookup_pdd_share_goods_id("https://yangkeduo.com.evil.example/goods2.html?ps=abc"))
        self.assertIsNone(lookup_pdd_share_goods_id("https://mobile.yangkeduo.com/goods2.html?goods_id=1"))
        self.assertIsNone(lookup_pdd_share_goods_id("https://mobile.yangkeduo.com/goods2.html"))


if __name__ == "__main__":
    unittest.main()
