# 数据模型说明

## Product（商品）

保存平台级商品信息。`platform` 使用平台代码：`taobao`、`tmall`、`jd`、`pdd`、`manual`。`external_product_id` 只保存从链接解析出来的商品编号，不代表已经获取了商品实时数据。

## ProductVariant（SKU / 规格）

一个商品可以有多个 SKU。`package_amount` + `package_unit` 表示一个内包装的净含量；`units_per_package` 表示一个可售 SKU 中包含多少个内包装。例如 `500 g × 2 袋` 表示 `package_amount=500`、`package_unit=g`、`units_per_package=2`。

## ComparisonSession（比较清单）

以 UUID 作为主键，保存一轮比较。当前未实现用户归属字段，因此仅限本地开发。

## ComparisonItem（比较项）

保存一个店铺 / SKU / 价格方案。为了避免源商品资料修改后改变历史计算，商品标题、平台、规格和数量规则会复制为快照字段。`unit_price` 是一个可售 SKU 的价格，`purchase_quantity` 是购买 SKU 数量。

## 优惠规则

当前将一条规则内嵌到 ComparisonItem：

- `none`：无优惠。
- `fixed`：直接减固定金额。
- `threshold`：达到 `promotion_threshold` 后减 `promotion_value`。
- `percent`：达到门槛后减 `promotion_value` 百分比，可使用 `promotion_max_discount` 封顶。

当前版本不支持优惠券叠加、互斥、跨商品分摊。
