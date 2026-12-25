# 商品信息自动识别方案实测对比

测试日期：2026-12-25
测试环境：Windows，本机网络；后端 `http://127.0.0.1:8000`，前端 `http://127.0.0.1:5173`
测试目标：粘贴商品链接 / 分享文案后，能否自动得到商品名称、价格等商品信息。

## 结论

| 方案 | 做法 | 实测结果 | 是否采用 |
|---|---|---|---|
| A. 淘宝官方 API | 调用已实现的 `taobao.item.detail.get` 适配器 | 未配置 `TAOBAO_APP_KEY` / `TAOBAO_APP_SECRET`，状态为 `needs_credentials`，接口返回 503 | 保留，需凭证后启用 |
| B. 分享文案预填 | 纯字符串解析分享文案里的 `「商品名」`、`到手价¥89.90` 等 | **稳定可用**，淘宝短链与京东详情链接均正确提取；已接入确认弹窗预填 | **是（已实现）** |
| C. 服务端直接抓取商品页 | 用浏览器 UA 请求商品详情页 / 价格接口 | 淘宝、天猫跳登录；京东返回通用壳页；拼多多只有前端壳与文案，均无商品数据 | 否 |
| D. 拼多多分享码展开 | 对 `goods2.html?ps=…` 读取一次 HTTPS 307 的 `Location` 取 `goods_id` | **可用**，只得到商品编号（标题、价格仍需分享文案或手工填写） | 是（仅限拼多多 `ps` 链接） |

结论：**方案 B 最有效且稳定**；方案 A 在拿到开放平台凭证后可作正式数据源；方案 C 在当前网络与平台风控下不可用，且与项目既定的合规边界冲突。

## 实测明细

### A. 淘宝官方 API

- `GET /api/providers/status/`（演示账号登录后）：`taobao.credentials_configured=false`、`enabled=false`、`status="needs_credentials"`；`jd`、`pdd` 为 `adapter_pending`。
- `POST /api/providers/taobao/item-lookup/` 返回 HTTP 503：
  `{"detail":"淘宝官方 API 适配器尚未启用。请先配置凭证并显式设置 TAOBAO_API_ENABLED=true。"}`
- 说明：代码链路已存在（`providers/services/taobao.py`、`TaobaoItemLookupAPIView`、前端"尝试淘宝官方接口补全"按钮），只差服务端凭证和启用开关。京东、拼多多尚未实现适配器。

### B. 分享文案预填（已实现）

输入示例 1（淘宝短链分享文案）：

```
【淘宝】https://m.tb.cn/h.abc123 CZ0001 「三只松鼠每日坚果 750g/30袋」 到手价¥89.90 点击链接直接打开
```

解析结果：`status=needs_resolution`、`platform=taobao`、`title_hint="三只松鼠每日坚果 750g/30袋"`、`price_hint="89.90"`。

输入示例 2（京东详情链接 + 分享文案）：

```
【京东】https://item.jd.com/100012345678.html 「Apple iPhone 15 128G 黑色」 京东价￥5,999
```

解析结果：`status=parsed`、`platform=jd`、`product_id=100012345678`、`title_hint="Apple iPhone 15 128G 黑色"`、`price_hint="5999.00"`。

浏览器端到端（登录 → 粘贴示例 1 → 点击"识别商品链接"）：确认弹窗自动填入商品名称「三只松鼠每日坚果 750g/30袋」、SKU 售价 `89.90`，并提示"已从分享文案预填…请核对后再确认"。

规则与边界：
- 标题来源：「」/『』/“” 引号内容，或 `商品名称：` / `商品标题：` / `标题：` / `品名：` 标签。
- 价格来源：`到手价 / 券后价 / 活动价 / 现价 / 售价 / 价格 / 京东价 / 淘宝价 / 拼单价` 后跟的金额，或 `¥` / `￥` 金额（排除 `满¥300` 等门槛词，避免误提取）。
- 仅解析用户粘贴的文字，不联网；提取结果只是预填建议，用户仍需勾选确认；短链仍不展开（拼多多 `ps` 分享码的处理见 D）。
- 后端单测覆盖：淘宝短链、京东文案、纯链接无提示、`商品名称：` 标签、门槛金额不误判，共 5 项。

### C. 服务端直接抓取（curl + Chrome UA，2026-12-25 实测）

| 请求 | HTTP | 返回大小 | 结果 |
|---|---|---|---|
| `https://item.taobao.com/item.htm?id=700000000000` | 200 | 5,365 B | 内容跳转到 `login.taobao.com` / `login.m.taobao.com` 登录页，无商品数据 |
| `https://detail.tmall.com/item.htm?id=700000000000` | 200 | 5,368 B | 同上，天猫登录页 |
| `https://item.jd.com/100012043978.html` | 200 | 35,947 B | 仅通用京东页面（标题为"京东(JD.COM)-正品低价…"），无 `sku-name` / 价格字段，脚本跳转 `api.m.jd.com` |
| `https://mobile.yangkeduo.com/goods.html?goods_id=100000000000` | 200 | 66,991 B | 前端壳页面，只有多语言文案（含 `goods_name` 词条名），无商品数据 |
| `https://p.3.cn/prices/mgets?skuIds=J_100012043978` | 000 | 0 B | 连接超时（5 秒无响应） |

补充：此前对短链（`m.tb.cn` / `u.jd.com` / `3.cn` / `p.pinduoduo.com`）的既定处理是只识别、不自动跟随；直接抓取还涉及登录态、验证码、Cookie 与平台条款问题，不适合作为稳定功能。

### D. 拼多多分享码链接（`?ps=` 参数，已实现）

输入：`https://mobile.yangkeduo.com/goods2.html?ps=Halg5e0hcS`

- 该链接中 `ps` 是拼多多不透明分享码，URL 本身不含 `goods_id`，纯字符串解析只能识别到平台。
- 实测直接请求该链接返回 `HTTP 307 Temporary Redirect`，`Location` 形如 `https://mobile.yangkeduo.com/goods2.html?goods_id=1043774606306&page_from=35&…`。
- 已实现 `lookup_pdd_share_goods_id`：仅在域名属于 `*.yangkeduo.com` / `*.pinduoduo.com` / `*.pdd.com`、路径为 `/goods*.html`、带 `ps` 且没有 `goods_id` 时触发；使用 HTTPS、不跟随跳转、不读取页面正文，只取 `Location` 里的 `goods_id`；超时 5 秒；遵循 `HTTPS_PROXY` 等系统代理；任何失败都返回 `None` 并回退为 `needs_confirmation` 提示手动填写。
- 实测结果：`status=parsed`、`platform=pdd`、`product_id=1043774606306`；若同时粘贴分享文案，「商品名」与价格的预填照常生效。标题和实时价格仍无法取得（商品页为 JS 壳页面，不抓取）。

## 后续可选

1. 若申请到淘宝开放平台 `AppKey` / `AppSecret`：配置 `.env`（`TAOBAO_APP_KEY`、`TAOBAO_APP_SECRET`、`TAOBAO_API_ENABLED=true`），弹窗内"尝试淘宝官方接口补全"按钮即可返回官方 JSON；当前仍需人工核对，不自动回填价格。
2. 京东、拼多多如具备联盟 / 开放平台资质，可参照 `providers/services/taobao.py` 增加适配器。
3. 分享文案预填可按真实遇到的文案格式继续补充规则（例如更多价格标签、规格文本）。
