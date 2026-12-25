# 开发状态（第四阶段更新）

## 已完成

- Django/DRF 基础工程、商品/SKU、比较清单、比较项与 Decimal 价格引擎。
- 注册、登录、当前用户和退出登录 API；启用 TokenAuthentication。
- 商品、比较清单和比较项按当前登录用户隔离；旧迁移中的 owner 保持 nullable，未归属的旧数据不暴露给新用户。
- 链接解析仅分析输入字符串，识别淘宝、天猫、京东和拼多多常见链接，不访问用户提供的 URL、不跟随短链。
- 优惠资格确认、百分比优惠上限校验、优惠前/后包邮门槛口径。
- 淘宝 TOP `taobao.item.detail.get` 官方 API 客户端：MD5 签名、固定官方 HTTPS endpoint、超时、响应大小限制、错误处理；仅配置 AppKey/AppSecret 且显式开启后才允许调用。
- 淘宝官方 API 查询端点 `/api/providers/taobao/item-lookup/`，按用户限流30次/小时。
- 官方平台状态 API `/api/providers/status/`；京东/拼多多仍明确显示适配器待完成。
- Vue 前端注册/登录、商品和优惠编辑、后端 API 联调逻辑，并增加淘宝官方 API 可选查询入口。
- 相关开发、平台接入及安全策略文档。

## 已执行验证

在本次生成环境中执行：

```bash
cd backend
PYTHONPATH=. python -m unittest tests.test_link_parser tests.test_price_engine apps.providers.tests -v
python -m compileall -q .
```

- 28 项标准库单元测试通过，覆盖四平台链接字符串识别、仿冒域名拒绝、短链不跳转、价格/优惠规则和淘宝签名客户端（用 mock 响应，不发出真实平台请求）。
- Python 源码语法编译检查通过。

## 尚未执行 / 尚未完成

- 当前生成环境没有安装 Django/DRF，且无法可靠连接 PyPI；因此 `manage.py check`、Django migrations、认证与权限 API 集成测试没有执行。
- 当前环境无法可靠连接 npm registry；Vue `npm run typecheck` 和 `npm run build` 尚未执行。
- 没有用户提供的真实淘宝 AppKey/AppSecret，也没有启用线上查询，因此没有进行真实淘宝 API 网络调用。
- 京东、拼多多官方 API 适配器尚未实现；具体资格、接口权限和数据字段须在开发者控制台核实。
- Token 尚无自动过期/刷新机制；公网部署前必须继续完成安全加固。

## 本地依赖安装后验证

```bash
# backend
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py test

# frontend
npm install
npm run typecheck
npm run build
```
