# CartCompare 平台商品数据接入核查（更新于 2026-12-24）

## 当前实现状态

- 链接解析器主要分析用户提供的 URL 字符串，不访问商品页面、不展开短链接；唯一例外：拼多多分享码链接（`goods2.html?ps=…`）读取一次 HTTPS 重定向响应头以取得 `goods_id`，不跟随跳转、不读取页面正文。
- 已实现淘宝 TOP `taobao.item.detail.get` 官方客户端与查询端点；默认关闭，未提供真实凭证，未发出真实网络请求。
- 京东、拼多多尚未实现在线 API 适配器。

## 淘宝 / 天猫

淘宝开放平台的 `taobao.item.detail.get` 文档将其标记为免费开放 API、无需终端用户授权；请求仍必须提供平台分配给应用的 AppKey、AppSecret 签名、时间戳、方法名、商品 ID 和字段列表。正式 HTTPS 地址为 `https://eco.taobao.com/router/rest`。查询字段包括 `item`、`price`、`delivery`、`skuBase`、`skuCore`、`trade`、`feature`、`props`。

官方资料：
- 商品详情接口：[taobao.item.detail.get](https://developer.alibaba.com/docs/api.htm?apiId=28383)
- 淘宝开放平台：[开发者入口](https://open.taobao.com/)
- 官方签名说明与示例：[TOP API 文档](https://developer.alibaba.com/docs/doc.htm?articleId=122464&docType=1&treeId=846)

工程中已实现：
- MD5 签名（参数按 key 排序，AppSecret 前后包裹）。
- 固定官方 endpoint，不接受外部 URL。
- 8 秒请求超时与 2 MB 响应上限。
- API 错误响应与超时的安全错误处理。
- `POST /api/providers/taobao/item-lookup/`，需登录，每用户每小时最多30次。
- 只有设置 `TAOBAO_API_ENABLED=true`，且服务端配置 `TAOBAO_APP_KEY`、`TAOBAO_APP_SECRET` 时才启用。

示例环境变量见 `.env.example`。切勿将 AppSecret 放在 Vue 的环境变量或浏览器端。

**数据限制：** 官方详情 API 数据不是当前用户最终结算价。SKU 选择、用户资格、收货地区、店铺券、平台券、红包、支付方式、运费和限时促销可能改变最终金额。当前端点仅返回接口数据，不自动生成已确认的价格或 SKU。

优惠查询 `taobao.ump.promotion.get` 有单独的接口和授权条件，且平台营销优惠数据不等于个人账户必然可用的券；当前不自动合并。

## 京东

需要先确定业务接入路径：京东商家开放平台用于商家经营业务；京东联盟是推广/联盟业务，两者接口与资质不应混用。商品查询接口是否适用于 CartCompare 的消费者比价场景，需要根据应用类别、媒体资质、接口权限和字段许可在官方控制台核验。

官方入口：
- [京东开放平台](https://open.jd.com/)
- [京东联盟开放平台](https://union.jd.com/openplatform)

当前没有实现京东在线查询适配器。

## 拼多多

拼多多开放平台及多多进宝体系存在商品详情相关 API，但能否调用取决于开发者应用类别、资质、授权和接口范围。不得假定普通个人开发者可以无条件调用全量商品详情。

官方入口：
- [拼多多开放平台](https://open.pinduoduo.com/)
- [多多进宝](https://jinbao.pinduoduo.com/)

当前没有实现拼多多在线查询适配器。

## 通用价格可信度规则

- `official_api`：说明字段来自平台授权接口；不自动代表用户最终可成交价格。
- `checkout_page`：由用户根据当前账号、地区、SKU 和结算页核对后录入。
- `user_input`：用户手动录入。
- `estimated`：算法估值。

正式接入时每个适配器应返回数据来源、采集时间、商品/SKU ID、区域口径和字段置信度。

## 禁止的技术路线

不实现自动登录、收集账号密码/Cookie、验证码绕过、浏览器指纹伪装、隐藏式页面抓取、未授权短链跳转或高频请求。外部 API 只能连接固定官方域名，并遵守应用授权范围及速率限制。
