# CartCompare

CartCompare 是面向中国大陆消费者的跨平台真实到手价比较工具。用户粘贴淘宝、天猫、京东、拼多多等商品链接，确认商品规格与售价，再录入优惠和运费，计算预计支付金额与标准化单位成本；支持多优惠券组合与满减凑单分析。

## 工程组成

- `frontend/`：Vue 3 + TypeScript + Vite 7 + Element Plus 前端，单页应用，包含链接解析、商品方案管理、多优惠编辑、结果排名、凑单分析和历史记录。
- `backend/`：Django 6.1 + Django REST Framework 3.18 后端，Django 仅依赖这两个包，本地使用 SQLite。包含 Token 鉴权、用户级数据隔离、链接字符串解析、商品/SKU、比较清单、多优惠规则、`Decimal` 价格引擎和满减凑单优化。
- `docs/`：当前状态（`STATUS.md`）、变更记录（`CHANGELOG.md`）、最初 UI 交互原型；`docs/archive/` 为历史阶段文档。

## 本地启动（Windows PowerShell）

### 1. 后端

```powershell
cd backend
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
Copy-Item .env.example .env   # 可选；默认配置可直接本地运行
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

### 2. 前端（另开一个 PowerShell）

```powershell
cd frontend
npm ci          # 或 npm install
npm run dev
```

浏览器打开 `http://127.0.0.1:5173/`。Vite 已将 `/api` 代理到 `http://127.0.0.1:8000`。

完成一次依赖安装后，也可以直接双击仓库根目录的 `start.bat`：会分别打开后端、前端两个命令行窗口，并自动打开浏览器访问前端。

Vite 7 需要 Node.js 20.19+ 或 22.12+。

## 验证命令

后端（需先安装 `requirements.txt`）：

```powershell
cd backend
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

不依赖 Django 的纯业务逻辑单测（48 项）：

```powershell
python -m unittest tests.test_link_parser tests.test_price_engine tests.test_promotion_engine tests.test_cart_optimizer -v
```

前端：

```powershell
cd frontend
npm run typecheck
npm run build
```

最近一次验证记录见 `docs/STATUS.md`。当前后端共 73 项测试（48 项纯 Python + 25 项 Django 测试），全部通过；前端类型检查与生产构建通过，`frontend/package-lock.json` 已提交。

## 当前功能边界

1. 链接解析主要读取用户粘贴的文本：识别平台域名及部分商品编号，并从分享文案（如 `「商品名」`、`到手价¥89.90`）提取标题与价格提示供预填，仍需用户核对；不抓取平台页面内容、不展开淘宝/京东短链。唯一例外是拼多多分享码链接（`goods2.html?ps=…`）：后端只读取一次 HTTPS 重定向响应头取 `goods_id`，不跟随跳转、不读取正文；展开失败时回退为提示手动填写。三种识别方案的实测对比见 `docs/LINK_INFO_EVALUATION.md`。
2. 商品名称、SKU、规格、价格、优惠资格由用户确认；正式平台数据需要接入平台允许的授权 API。
3. 单个比较项最多支持 12 条额外优惠规则；多券叠加要求所有被选规则显式允许叠加且不在同一互斥组。凑单算法只使用用户手动提供的候选商品。
4. Token 鉴权为 DRF 默认 `Token` 模型（每用户一个 Token）：多端登录共用同一 Token，登出会失效全部设备。仅适合本地/内网 MVP，直接上公网前需换短期令牌或 HttpOnly Cookie，并补齐邮箱验证、密码重置、账号注销、隐私政策等。
5. 淘宝官方 `taobao.item.detail.get` 客户端已实现但默认关闭，需服务端配置 `TAOBAO_APP_KEY` / `TAOBAO_APP_SECRET` 并设置 `TAOBAO_API_ENABLED=true`；查询结果仅展示 JSON 供人工核对，不自动回填价格。京东、拼多多适配器尚未实现。
6. 比较项添加后不支持修改商品标题/SKU/规格，只能删除后重加；清单支持重命名与删除，历史记录返回最近 50 条，无分页。
7. 生产部署：`DJANGO_DEBUG=False` 时必须设置强 `DJANGO_SECRET_KEY`（留空或示例占位值会启动报错）；`DJANGO_TRUST_PROXY_SSL=True` 时启用 `SECURE_PROXY_SSL_HEADER`；已配置 `STATIC_ROOT`；`BrowsableAPIRenderer` 仅 DEBUG 开启。限流缓存默认进程内 LocMem，多进程部署请通过 `DJANGO_CACHE_BACKEND` / `DJANGO_CACHE_LOCATION` 配置共享缓存。详见 `backend/docs/SECURITY_AND_DATA_POLICY.md`。

## 核心设计原则

- 金额由 Python `Decimal` 计算，API 输出统一为两位小数字符串，单位成本四位小数字符串。
- 重量统一每 100g、容量统一每 100ml、件数按每件比较单位成本。
- 明确区分 URL 解析结果、用户确认数据和授权数据源。
- 计算结果是估算值，最终金额以电商平台结算页为准。

## 文档索引

- `docs/product-intro/`：产品介绍演示文稿（`CartCompare产品介绍.pptx`）、版式设计说明 `DESIGN.md`、讲稿 `STORY.md` 及 `slides/` 源文件与界面截图 `assets/`
- `docs/STATUS.md`：当前能力、最近验证记录与已知限制
- `docs/CHANGELOG.md`：变更记录
- `docs/LINK_INFO_EVALUATION.md`：分享文案预填、淘宝官方 API、直接抓取三种商品识别方案的实测对比
- `backend/docs/API_EXAMPLES.md`：API 请求示例
- `backend/docs/PROMOTION_RULES.md`、`backend/docs/CART_OPTIMIZER.md`：优惠与凑单规则
- `backend/docs/DATA_MODEL.md`、`backend/docs/FRONTEND_INTEGRATION.md`
- `backend/docs/PLATFORM_API_ACCESS.md`：各平台官方 API 申请与接入边界
- `backend/docs/SECURITY_AND_DATA_POLICY.md`：安全与部署要求
- `backend/docs/WINDOWS_QUICKSTART.md`：Windows 启动步骤
- `backend/docs/ROADMAP.md`：后续规划
- `docs/archive/`：Phase 3–5 历史状态文档（内容已过期，仅作记录）

## 许可证

MIT License，见 `LICENSE`。第三方依赖遵循各自许可证（Vue、Vite、Element Plus 均为 MIT）。
