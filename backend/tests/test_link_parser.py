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

    def test_missing_url_is_invalid(self):
        self.assertEqual(parse_product_link("没有链接").status, "invalid")


if __name__ == "__main__":
    unittest.main()
