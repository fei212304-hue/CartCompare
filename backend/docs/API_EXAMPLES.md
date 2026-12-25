# API 示例与认证

除注册、登录外，所有 API 均需要请求头：`Authorization: Token <token>`。

先注册或登录：

```http
POST /api/auth/register/
Content-Type: application/json

{"username":"student_one","email":"one@example.com","password":"CartCompare!2026"}
```

登录：

```http
POST /api/auth/login/
Content-Type: application/json

{"username":"student_one","password":"CartCompare!2026"}
```

响应均包含 `token` 与 `user`。当前用户：`GET /api/auth/me/`；退出：`POST /api/auth/logout/`。

平台连接器状态：`GET /api/providers/status/`。注意该接口报告接入状态，不代表已调用真实平台 API。

更多比较接口沿用原有 API 路径，需在请求中添加 Token 头。价格来源和优惠资格字段参阅 `DATA_MODEL.md` 与 `PLATFORM_API_ACCESS.md`。


## 淘宝官方商品详情查询（可选）

`POST /api/providers/taobao/item-lookup/`，需要 Token。该接口只有在服务端同时配置 `TAOBAO_APP_KEY`、`TAOBAO_APP_SECRET` 并设置 `TAOBAO_API_ENABLED=true` 后才会调用淘宝 TOP 固定 API 地址。请求只接受淘宝/天猫商品详情链接；后端先从 URL 字符串提取商品 ID，再请求官方 API，不会访问用户提供的 URL。

```json
{
  "url": "https://item.taobao.com/item.htm?id=543185214071"
}
```

响应包含 `data_source=official_api`、`fetched_at`、平台商品详情字段以及 `price_confirmed=false`。这代表数据来自接口，不代表该价格已适用于用户所选 SKU、收货地区或账号优惠；必须核对平台最终结算页。当前接口不会把返回数据自动保存为已确认 SKU。查询限流为每用户30次/小时。

平台连接状态：`GET /api/providers/status/`。

## Phase 5：多优惠组合

`PUT /api/comparison-items/{item_id}/promotions/`

```json
{
  "promotions": [
    {
      "name": "店铺满100减20",
      "promotion_type": "threshold",
      "threshold": "100.00",
      "value": "20.00",
      "max_discount": null,
      "eligible": true,
      "stackable": true,
      "exclusive_group": "",
      "threshold_basis": "original_subtotal",
      "priority": 10,
      "note": "已领取并确认可用"
    },
    {
      "name": "平台9折券",
      "promotion_type": "percent",
      "threshold": "0.00",
      "value": "10.00",
      "max_discount": "15.00",
      "eligible": true,
      "stackable": true,
      "exclusive_group": "",
      "threshold_basis": "remaining_subtotal",
      "priority": 20,
      "note": "平台规则允许叠加"
    }
  ]
}
```

优惠组合采用保守规则：每张优惠都需要明确设置 `eligible=true`；多张优惠同时使用时，必须全部设置 `stackable=true`；相同 `exclusive_group` 最多只能使用一张。单个商品方案最多12条额外优惠规则。优惠按 `priority` 升序执行，百分比优惠基于当前剩余商品金额计算。

## Phase 5：满减凑单优化

`POST /api/comparisons/{session_id}/cart-optimization/`

```json
{
  "item_id": 123,
  "base_subtotal": "85.00",
  "threshold": "100.00",
  "threshold_discount": "20.00",
  "promotion_eligible": true,
  "max_additional_spend": "30.00",
  "candidates": [
    {"name": "纸巾", "unit_price": "7.50", "max_quantity": 2, "utility_score": 4},
    {"name": "笔记本", "unit_price": "16.00", "max_quantity": 1, "utility_score": 5}
  ]
}
```

接口只会在用户提交的候选商品中做有界背包计算，不会自动搜索或抓取平台商品。`base_subtotal` 可填当前同店购物车商品金额；不填写时使用所选方案的 SKU 售价乘购买数量。响应提供加购金额、解锁优惠、加购后预计订单金额与相对当前金额的净支出变化。为控制计算规模，最多20种候选商品，每种最多10件，最高预算500元；同一加购金额下优先选择用户实用度评分更高、件数更少的组合。
