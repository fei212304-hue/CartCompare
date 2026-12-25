import unittest

from apps.catalog.services.link_parser import parse_product_link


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


if __name__ == "__main__":
    unittest.main()
