# CartCompare Phase 5：多优惠组合与凑单优化

## 已实现

1. 新增 `ComparisonPromotion`，一个商品方案可关联多条额外优惠规则。
2. 新增 `PUT /api/comparison-items/{id}/promotions/`，用于替换优惠规则列表。
3. 新增 `GET /api/comparison-items/{id}/promotions/`，用于读取优惠规则。
4. 价格计算引擎最多枚举12条优惠规则的组合，使用资格必须明确确认。
5. 组合叠加规则：只有所有被选优惠都标记 `stackable=true` 才能组合；相同 `exclusive_group` 最多选一条。
6. 优惠按照 `priority` 升序执行；固定金额和百分比优惠按当前剩余金额扣减；满减门槛可按优惠前或前序优惠后的金额判断。
7. 新增 `POST /api/comparisons/{session_id}/cart-optimization/`，只对用户提供的候选商品执行有界背包优化。
8. 前端新增多优惠编辑器、优惠组合结果明细和满减凑单面板。

## 优惠组合规则

- `eligible=false` 的优惠绝不计入。
- 单张不可叠加优惠可以单独使用。
- 多张优惠组合时，每一张都必须显式允许叠加。
- 同一互斥组最多选择一张。
- 单个商品方案最多12条额外优惠；超出后返回校验错误。
- 原有单优惠字段继续兼容；它被视为独立、不可叠加的主优惠。若希望多张券组合，请确保券之间的规则由用户按平台实际说明录入。

## 凑单算法范围

凑单优化使用用户自己输入的候选商品，不搜索、不抓取、不推荐平台商品。算法以分为整数单位执行有界背包 DP：

- 当前购物车金额、满减门槛、满减金额由用户输入。
- 候选商品最多20种，每种最多10件。
- 最高加购预算最多500元。
- 优先选择达到门槛所需的最低加购金额；相同金额时按用户提供的实用度分数和件数排序。
- `incremental_net_cost = additional_spend - discount_unlocked`，不把加购商品的价值当作现金节省。
- 若当前购物车已达门槛，系统不会建议额外加购。

## API

详见 `API_EXAMPLES.md` 的 Phase 5 部分。

## 验证情况

已在无 Django 依赖的纯 Python 环境执行：

```bash
PYTHONPATH=. python -m unittest tests.test_promotion_engine tests.test_cart_optimizer tests.test_price_engine tests.test_link_parser -v
```

36项测试通过。Python 源文件通过 `py_compile`。Django 数据库迁移与 API 集成测试因当前运行环境未安装 Django、依赖安装环境不可用，尚未执行；Vue 完整构建同样需要在可安装 npm 依赖的本地环境运行。
