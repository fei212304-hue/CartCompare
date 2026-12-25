# 第四阶段：规则准确性、安全与官方数据接入准备

## 已完成

- 比价清单、商品和比较项增加用户 owner 关联，并在查询、修改、删除和计算时按当前用户隔离。
- 新增注册、登录、当前用户、退出登录 API；使用 DRF TokenAuthentication。
- 注册和登录使用匿名请求限流；密码最少 10 位并启用 Django 密码校验器。
- 新增官方平台连接状态 API：`GET /api/providers/status/`。该接口只报告接入状态，不会伪称已抓取实时数据。
- 新增淘宝 TOP `taobao.item.detail.get` 客户端与 `/api/providers/taobao/item-lookup/` 查询端点：使用官方固定 HTTPS endpoint、MD5 签名、8秒超时、2MB响应上限和每用户30次/小时限流；默认关闭，必须由服务端显式配置并启用。
- 前端商品确认弹窗增加“尝试淘宝官方接口补全”按钮，接口返回仍标记为未确认价格。
- 优惠券须由用户确认符合资格才参与计算。
- 包邮门槛支持“优惠前金额”与“优惠后金额”两种口径。
- 结果中回传价格来源与价格确认状态。
- 前端新增登录/注册页、退出登录、优惠资格复选框、包邮门槛口径、价格来源和核验状态。
- 新增平台 API 接入核查与安全策略文档。

## 验证

- 28 项纯 Python 单元测试通过：链接解析、价格计算、淘宝签名参数与 Mock API 响应；未发出真实淘宝网络请求。
- Python `compileall` 语法编译检查通过。
- 纯 Python 价格引擎与链接解析单元测试可在不安装 Django 的情况下运行。
- 本环境未安装 Django/DRF，且不能从 PyPI 安装依赖，因此本阶段的 Django migration、API 集成测试和 Vue 构建仍需在开发者电脑安装依赖后验证。

## 尚未完成

- 淘宝真实在线查询仍需配置并启用 AppKey/AppSecret，未进行真实网络调用；API 数据也不能替代用户的 SKU/地区/结算价核验。
- 京东、拼多多平台官方 API 适配器仍待实现，并需先验证具体应用资质与接口权限。
- Token 自动过期/刷新、邮箱验证、密码重置与账号注销。
- 多优惠券叠加、平台券/店铺券跨商品分摊、全购物车满减凑单优化。
- 真实 SKU 自动识别、地区运费与平台最终结算价核验。

## 运行测试

在 `backend/` 目录：

```bash
python -m unittest tests.test_link_parser tests.test_price_engine apps.providers.tests
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py test apps.accounts apps.catalog apps.comparisons
```

在 `frontend/` 目录：

```bash
npm install
npm run typecheck
npm run build
```
