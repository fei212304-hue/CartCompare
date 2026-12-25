# CartCompare 当前状态

更新日期：2026-12-25

## 验证环境

- 后端：Python 3.13.14、Django 6.1.4、Django REST Framework 3.18.3、SQLite
- 前端：Node.js 22.22.2、npm 10.9.7、Vite 7.3.8

## 最近一次验证记录（2026-12-25）

| 检查项 | 命令 | 结果 |
|---|---|---|
| Django 系统检查 | `python manage.py check` | 通过，0 issues，无告警 |
| 迁移一致性 | `python manage.py makemigrations --check --dry-run` | 通过，No changes detected（最新迁移 `comparisons/0004`）|
| 全部后端测试 | `python manage.py test` | **73 项通过**（48 项纯 Python 单测 + 25 项 Django 测试）|
| 纯 Python 单测 | `python -m unittest tests.test_link_parser tests.test_price_engine tests.test_promotion_engine tests.test_cart_optimizer` | 48 项通过 |
| 前端类型检查 | `npm run typecheck` | 通过，无错误 |
| 前端生产构建 | `npm run build` | 通过：1652 modules，`dist/assets/index-*.js` 487.69 kB（gzip 167.50 kB）、CSS 130.32 kB（gzip 19.50 kB），无 chunk 体积告警 |
| 锁文件 | `frontend/package-lock.json` | 已由 `npm install --registry https://registry.npmmirror.com` 生成并提交 |

### API 边界行为（临时脚本实测，非测试套件）

| 场景 | 结果 |
|---|---|
| 优惠 `value=-5`、`max_discount=-1`、`percent value=150` | 均 400，不再 500，也不会落库 |
| `percent` 类型 `value>100` 创建比较项 | 400 |
| 删除正被比较项引用的商品 | 204，比较项保留快照并可继续计算 |
| 删除拥有数据的用户 | 级联成功，无 `ProtectedError` |
| 换用户访问他人的清单 / 比较项 / 计算 / 凑单 / 修改 | 全部 404 |
| 未登录访问计算、状态接口 | 401 |
| 未登录调用 `/api/links/parse/` | 200（仅字符串解析）|
| 比较项少于 2 个时计算 | 400，提示至少两个方案 |
| 登录 / 注册限流 scope 拆分 | `login` 20/hour、`register` 10/hour（按 IP，LocMem 缓存）|

## 当前能力

- 链接字符串解析（淘宝/天猫/京东/拼多多域名与商品编号，及分享文案中「商品名」/价格提示的预填）；拼多多 `?ps=` 分享码链接会向拼多多域名读取一次 HTTPS 重定向响应头以取得 `goods_id`（不跟随跳转、不读正文），其余解析不联网
- 注册 / 登录 / 登出（DRF Token），用户级数据隔离
- 比较清单：创建、读取、重命名、删除；历史列表返回最近 50 条
- 比较项：添加、读取、修改费用与优惠字段、替换多优惠列表、删除；删除后保留商品快照
- 多优惠组合：最多 12 条/项，显式资格与叠加关系，互斥组，封顶，满减门槛
- 预计支付金额排序与单位成本（每 100g / 每 100ml / 每件）标注
- 满减凑单优化（用户提供候选商品，最多 20 种 × 10 件，预算上限 500 元）
- 淘宝官方商品详情客户端（默认关闭，需配置 AppKey/AppSecret）

## 已知限制

1. 比较项不支持修改商品标题、SKU、规格（需删除后重加）。
2. 同一链接每次添加都会新建商品记录，未做去重。
3. 淘宝官方接口返回的 JSON 仅展示，不自动回填价格/规格；`official_api` 来源保留给后端授权数据导入（当前客户端不可提交）。
4. 历史记录固定截断为最近 50 条，无分页。
5. DRF 默认 Token 每用户一个：多端共用，登出失效全部设备；无过期与刷新。
6. 限流默认使用进程内 LocMem 缓存，多进程部署需配置共享缓存。
7. 前端 `App.vue` 仍为单文件主体（约 770 行，含登录、添加、结果、凑单、历史等页面，未引入 vue-router）；优惠券编辑器已抽取为 `components/CouponEditor.vue`，Element Plus 已按需注册 15 个组件并引入对应样式（JS 约 487 kB）。
8. 数据库为 SQLite，生产部署需换 PostgreSQL/MySQL。
