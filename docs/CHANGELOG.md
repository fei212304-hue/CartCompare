# Changelog

## 2026-12-25 — 拼多多分享码链接展开

- 反馈：`https://mobile.yangkeduo.com/goods2.html?ps=Halg5e0hcS` 识别不到商品编号。原因是 `ps` 为拼多多不透明分享码，URL 中不含 `goods_id`；实测该链接返回 `HTTP 307`，`Location` 带 `goods_id=1043774606306`。
- `link_parser` 新增 `lookup_pdd_share_goods_id`：仅对白名单拼多多域名（`*.yangkeduo.com` / `*.pinduoduo.com` / `*.pdd.com`）、路径为 `/goods*.html`、含 `ps` 且无 `goods_id` 的链接，发一次不跟随跳转的 HTTPS GET，只从 `Location` 解析 `goods_id`；不读页面正文、仅 HTTPS、超时 5 秒、遵循系统代理环境变量，失败回退为提示手动填写。
- `parse_product_link(..., allow_share_lookup=False)` 默认保持离线；`/api/links/parse/` 开启该开关。实测该链接解析为 `parsed / pdd / product_id=1043774606306`；带分享文案时标题与价格提示照常提取。
- 测试：新增 5 个解析单测（默认不联网、成功展开、失败回退、仅 `ps` 链接触发、非白名单/非 HTTPS 拒绝且不联网）与 1 个 API 用例，共 **73 项通过**（48 项纯 Python + 25 项 Django）。

## 2026-12-25 — 链接识别方案实测与分享文案预填

- 三种"粘贴链接自动识别商品信息"方案实测（详见 `docs/LINK_INFO_EVALUATION.md`）：
  - 直接抓取平台页面：淘宝/天猫跳登录页、京东返回通用壳页、拼多多只返回前端文案，均拿不到商品名/价格；不采用。
  - 淘宝官方 API：状态接口显示 `needs_credentials`，`item-lookup` 返回 503；需申请 AppKey/AppSecret 并启用后才有数据。
  - 分享文案预填：纯字符串解析，稳定可用，已实现。
- 后端 `link_parser` 新增 `title_hint` / `price_hint`：从「」/『』/“” 引号、`商品名称：` 标签提取商品名，从 `到手价/券后价/售价/京东价/¥…` 提取价格（排除 `满¥300` 等门槛词），均为预填建议；`/api/links/parse/` 同时接受 `url` 与 `share_text`。
- 前端确认弹窗自动预填商品名称与 SKU 售价（仍需用户勾选确认）；更新粘贴框占位示例、侧栏与表单提示。
- 测试：新增 4 个解析单测与 1 个 API 用例，共 **67 项通过**（43 项纯 Python + 24 项 Django）；`npm run typecheck`、`npm run build` 通过（JS 487.69 kB / CSS 130.32 kB）。
- 浏览器端到端实测：登录后粘贴含短链的淘宝分享文案，弹窗自动填入「三只松鼠每日坚果 750g/30袋」与售价 89.90，并提示需核对。

## 2026-12-25 — 评审修复

### 修复（P0，影响金额正确性或接口可用性）
- **固定金额优惠遵守门槛**：`fixed` 类型优惠现在先判断门槛是否满足（`promotion_engine.py`、`price_engine.py`），未达门槛不再直接减钱。
- **优惠券字段数值校验**：额外/主优惠的 `threshold`、`value`、`max_discount` 显式声明 `min_value=0`；`percent` 时 `value≤100`；负值返回 400 而非 500 或脏数据。
- **金额输出类型统一**：`calculate` 返回的 `subtotal/discount/shipping/other_fees/total` 为两位小数字符串，`unit_cost` 为四位小数字符串，`quantity_total` 为字符串，`applied_promotions[].discount` 同样格式化，与前端类型定义及其他接口一致。
- **删除商品/用户不再 500**：`ComparisonItem.product_variant` 改为可空 `SET_NULL`（迁移 `0004`），并新增 `product_external_id_snapshot`、`sku_id_snapshot` 快照字段（含历史数据回填）；删除商品后比较项保留快照可继续计算。
- **前端封顶/包邮门槛可清空**：移除 Element Plus `el-input-number` 不支持的 `clearable`，改为"不封顶 / 不启用"按钮设置 `null`。
- **包邮门槛 0 语义**：`free_shipping_threshold=0` 表示无门槛包邮（填写即按门槛判断）；`null` 表示不启用包邮规则。
- 其他小修复：比较清单支持重命名（PATCH）与删除（DELETE）；添加/修改比较项后刷新清单 `updated_at`；`price_source` 客户端可提交值保持为 `user_input` / `checkout_page` / `estimated`（`official_api` 仅保留给后端授权数据导入，避免用户把手工录入标成官方数据）。

### 安全与部署配置
- `BrowsableAPIRenderer` 仅在 `DEBUG=True` 时启用；生产仅返回 JSON。
- 新增 `STATIC_ROOT`（`backend/staticfiles`）。
- `DJANGO_TRUST_PROXY_SSL=True` 时启用 `SECURE_PROXY_SSL_HEADER`。
- `DJANGO_SECRET_KEY` 留空或仍为示例占位值时，若 `DJANGO_DEBUG=False` 则启动报错；本地开发留空使用内置开发密钥。
- 登录/注册限流拆分为独立 scope：`login` 20/hour、`register` 10/hour。
- `ALLOWED_HOSTS` 默认不再包含 `testserver`（Django 测试运行器会自动加入）。
- 环境变量示例 `.env.example` 更新：注释掉密钥占位值，新增代理 SSL 与共享缓存配置说明。

### 测试
- 新增用例覆盖：固定优惠门槛、负值/超 100% 校验、金额字符串输出、删除商品/用户、清单重命名与删除、登出失效 Token。
- 后端测试由 53 项增至 **62 项**（39 项纯 Python + 23 项 Django）。

### 前端与文档
- 补齐 `frontend/package-lock.json`；`npm run typecheck` 与 `npm run build` 首次验证通过。
- 重写根 `README.md`、`frontend/README.md`，更新 `backend/README.md` 的测试数量与部署说明。
- 新增 `docs/STATUS.md`、`docs/CHANGELOG.md`；Phase 3–5 等历史状态文档归档到 `docs/archive/`。
- 添加 GitHub Actions CI（后端测试 + 前端类型检查与构建）。

## 2026-12-25 — 许可证与前端打包优化

- 添加 MIT `LICENSE`；`frontend/package.json` 标注 `"license": "MIT"`；三份 README 的许可证说明同步更新。
- Element Plus 改为按需注册：`src/main.ts` 只注册实际使用的 15 个组件并引入对应组件样式（移除全量 `app.use(ElementPlus)` 与 `element-plus/dist/index.css`）。
  - 构建产物：JS 1,069.21 kB → **487.17 kB**（gzip 347.18 → 167.29 kB）；CSS 378.82 kB → **130.32 kB**（gzip 52.27 → 19.50 kB）；chunk > 500 kB 告警消失。
- 新增 `src/components/CouponEditor.vue`，替换新增弹窗与编辑弹窗中重复的优惠券编辑器模板（`App.vue` 793 → 773 行）。
- 验证：`npm run typecheck`、`npm run build` 通过；后端未改动，62 项测试仍通过。
