# CartCompare Backend

CartCompare 是一个面向中国大陆消费者的跨平台真实到手价比较工具。当前后端是 MVP 基础工程，提供商品/规格管理、商品链接字符串解析、比较清单、优惠规则和价格计算 API。

> **重要边界：** 链接解析器主要分析用户提交的 URL 字符串与分享文案，不抓取淘宝、天猫、京东或拼多多商品页面内容，不跟随短链跳转，不读取 Cookie、登录态或验证码，也不会声称取得实时商品价格。唯一例外：拼多多分享码链接（`goods2.html?ps=…`）会读取一次 HTTPS 重定向响应头以取得 `goods_id`（不跟随跳转、不读正文）。商品名称、SKU、价格与优惠资格必须由用户确认，或由后续经平台授权的数据适配器提供。

## 技术栈

- Python 3.13
- Django 6.1.4
- Django REST Framework 3.18.3
- SQLite（本地开发）
- Decimal 精确金额计算

版本依据：Django 官方下载页列出 6.1.4；DRF 3.18.3 的 PyPI 元数据显示支持 Django 6.1。

## 本地运行

```bash
# 1. 创建并启用虚拟环境
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

# 2. （可选）复制 .env.example 为 .env；本项目会读取简单 KEY=VALUE。
# Windows PowerShell：Copy-Item .env.example .env
# macOS / Linux：cp .env.example .env
# 淘宝 API 默认关闭；没有真实 AppKey/AppSecret 时无需配置。

# 3. 安装依赖
python -m pip install -r requirements.txt

# 4. 生成/应用数据库迁移
python manage.py migrate

# 5. 启动开发服务器
python manage.py runserver
```

API 根地址：`http://127.0.0.1:8000/api/`

Django Admin：`http://127.0.0.1:8000/admin/`（先执行 `python manage.py createsuperuser`）

## API 概览

| 方法 | 路径 | 用途 |
|---|---|---|
| POST | `/api/links/parse/` | 解析链接字符串，不访问网络 |
| GET / POST | `/api/products/` | 商品目录列表 / 创建商品及规格 |
| GET / PATCH / DELETE | `/api/products/{id}/` | 商品详情与维护 |
| POST | `/api/comparisons/` | 创建比较清单 |
| POST | `/api/comparisons/{uuid}/items/` | 向清单添加商品方案 |
| GET / PATCH / DELETE | `/api/comparisons/{uuid}/` | 获取、重命名或删除清单（DELETE 级联删除清单下比较项）|
| POST | `/api/comparisons/{uuid}/calculate/` | 计算并排序比较结果（金额字段为两位小数字符串，单位成本四位小数）|
| GET / PUT | `/api/comparison-items/{id}/promotions/` | 读取 / 替换商品方案的额外优惠规则 |
| POST | `/api/comparisons/{uuid}/cart-optimization/` | 对用户提供的候选商品进行满减凑单优化 |
| GET / PATCH / DELETE | `/api/comparison-items/{id}/` | 查看、修改或删除比较项 |
| GET | `/api/comparisons/history/` | 当前用户最近50条比较记录 |
| GET | `/api/providers/status/` | 查看各平台接入状态 |
| POST | `/api/providers/taobao/item-lookup/` | 使用已启用的淘宝官方 TOP API 查询商品详情 |

完整请求示例见 `docs/API_EXAMPLES.md`；前端接入流程见 `docs/FRONTEND_INTEGRATION.md`；Windows 启动步骤见 `docs/WINDOWS_QUICKSTART.md`。

## 价格计算规则（MVP）

1. `unit_price` 是一个可售 SKU/包装的价格。
2. 商品总量 = 每内包装净含量 × 每个 SKU 内包装数 × 购买 SKU 数。
3. 重量商品统一换算为 g，展示每100g；容量商品统一换算为 ml，展示每100ml；件数商品展示每件。
4. 兼容原有单条优惠字段，并新增每个商品方案最多12条额外优惠规则。
5. 多券组合要求所有被选优惠明确标记允许叠加；相同互斥组最多使用一条；未确认资格的优惠不会计入。
6. 百分比优惠的 `value=10` 表示在当前剩余商品金额上减价10%，不是最终支付原价的10%。
7. 包邮门槛可选择按优惠前或优惠后商品金额判断。
8. 满减凑单优化只使用用户提交的候选商品；最多20种、每种最多10件、预算上限500元。
9. 当前暂不支持跨店满减分摊、自动商品搜索、自动下单。
10. 金额按人民币分四舍五入；单位成本保留4位小数。

## 账号、安全与上线限制

当前已加入注册、登录、Token 认证和用户级数据隔离；除注册/登录与链接解析外，API 默认要求登录。限流按用途分 scope：`login` 20/hour、`register` 10/hour（均按 IP）、`provider_lookup` 30/hour、`user` 600/hour、`anon` 20/hour；多进程部署需通过 `DJANGO_CACHE_BACKEND` / `DJANGO_CACHE_LOCATION` 配置共享缓存，否则限流按进程各自计数。DRF 默认 `Token` 每用户一个：多端共用同一 Token，登出（`POST /api/auth/logout/`）会失效该用户全部 Token。淘宝官方详情 API 客户端已实现，但默认关闭，需服务端配置 AppKey/AppSecret 并显式设置 `TAOBAO_API_ENABLED=true`。

**当前仍是本地开发 MVP，不要直接部署到公网。** Token 尚无自动过期/刷新，前端当前使用 localStorage；公网发布前应改为安全的 HttpOnly/Secure/SameSite Cookie 或短期令牌方案，补齐邮箱验证、密码重置、账号注销、隐私政策、严格 CORS 白名单、HTTPS、生产数据库、日志脱敏和监控。

生产部署相关配置：
- `DJANGO_DEBUG=False` 时必须设置强随机 `DJANGO_SECRET_KEY`（留空或示例占位值会启动抛 `ImproperlyConfigured`）；本地开发留空会回退内置开发密钥。
- `DJANGO_TRUST_PROXY_SSL=True` 时启用 `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`，仅在 HTTPS 由可信反向代理终止时开启。
- `STATIC_ROOT = backend/staticfiles`，可在 `DEBUG=False` 前执行 `python manage.py collectstatic`。
- `BrowsableAPIRenderer` 仅在 `DEBUG=True` 时启用，生产仅返回 JSON。
- `ALLOWED_HOSTS` 默认 `127.0.0.1,localhost`（不再包含 `testserver`，Django 测试运行器会自动补充）。

链接解析不请求用户提供的远程 URL，避免 SSRF。淘宝适配器只向固定的官方 TOP HTTPS 地址发请求，不会向任意商品网址发起请求。京东和拼多多在线适配器仍待开发。

## 测试

纯业务逻辑测试（48 项，不依赖 Django）：

```bash
python -m unittest tests.test_link_parser tests.test_price_engine tests.test_promotion_engine tests.test_cart_optimizer -v
```

Django 项目检查与全量测试（需先安装 `requirements.txt`，共 73 项：48 项纯 Python + 25 项 Django 测试）：

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

测试覆盖链接解析、价格引擎、多优惠组合、凑单优化、淘宝签名与 Mock HTTP 响应，以及 API 集成（鉴权、隔离、清单重命名/删除、金额字符串格式、负值与超限校验、删除商品/用户级联）。最近一次验证记录见仓库根 `docs/STATUS.md`。

## 目录

```text
apps/accounts/      注册、登录、登出（Token）
apps/catalog/       商品、SKU、链接解析
apps/comparisons/   比价清单、比较项、优惠与价格计算、凑单
apps/providers/     淘宝官方 API 客户端与平台状态
config/             Django 项目配置
tests/              纯业务逻辑单元测试（48 项）
docs/               API 示例、业务规则与部署说明
```

## 许可证

MIT License，见仓库根目录 `LICENSE`。
