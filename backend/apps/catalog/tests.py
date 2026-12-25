from rest_framework.test import APITestCase


class ProductLinkParseAPITests(APITestCase):
    def test_parse_jd_link(self):
        response = self.client.post(
            "/api/links/parse/",
            {"url": "https://item.jd.com/100012345678.html"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["platform"], "jd")
        self.assertEqual(response.data["product_id"], "100012345678")

    def test_short_link_is_not_fetched(self):
        response = self.client.post(
            "/api/links/parse/", {"url": "https://m.tb.cn/h.example"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "needs_resolution")

    def test_parse_share_text_returns_hints(self):
        response = self.client.post(
            "/api/links/parse/",
            {
                "url": "https://item.jd.com/100012345678.html",
                "share_text": "【京东】https://item.jd.com/100012345678.html 「测试商品 500ml」 到手价¥19.90",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["platform"], "jd")
        self.assertEqual(response.data["title_hint"], "测试商品 500ml")
        self.assertEqual(response.data["price_hint"], "19.90")
