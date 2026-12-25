# CartCompare Frontend

Vue 3 + TypeScript + Vite 7 + Element Plus 前端，对接同仓库 `backend/` 的 REST API。

## 功能

- 粘贴淘宝、天猫、京东、拼多多商品链接，调用 `POST /api/links/parse/`。
- 淘宝/天猫商品确认弹窗可选择调用 `POST /api/providers/taobao/item-lookup/`；需后端启用官方 API 并配置 AppKey/AppSecret，结果仅展示 JSON 供人工核对。
- 用户注册/登录后通过 Token 访问个人比价清单；登出会失效该账号全部设备的 Token（DRF 默认 Token 每用户一个）。
- 对识别结果确认后补充商品标题、SKU、规格、售价和优惠条件。
- 创建比较清单并保存商品方案；清单可重命名、删除，历史记录列出最近 50 条。
- 编辑价格、购买数量、运费（含包邮门槛，0 表示无门槛包邮，null 表示不启用）和优惠规则（封顶可设为不封顶）。
- 多优惠券编辑器：每条规则可设类型、门槛、面值、封顶、资格、叠加与互斥组。
- 调用后端 Decimal 价格引擎，展示支付金额排名与单位成本排名。
- 比较结果页支持使用用户提供的候选商品做满减凑单分析。

## 技术栈

- Vue 3 + TypeScript
- Vite 7
- Element Plus
- Fetch API

## 环境要求

- Node.js 20.19+ 或 22.12+
- npm 10+

## 启动

先启动后端（另一个 PowerShell 窗口）：

```powershell
cd backend
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

再启动前端：

```powershell
cd frontend
npm ci
npm run dev
```

浏览器访问：`http://127.0.0.1:5173/`

Vite 已配置 `/api` 代理到 `http://127.0.0.1:8000`。如需修改后端地址，请编辑 `vite.config.ts` 中的代理 target。

## 与后端 API 的映射

- 链接解析：`POST /api/links/parse/`
- 创建清单：`POST /api/comparisons/`
- 添加方案：`POST /api/comparisons/{uuid}/items/`
- 修改方案费用：`PATCH /api/comparison-items/{id}/`
- 替换优惠列表：`PUT /api/comparison-items/{id}/promotions/`
- 满减凑单分析：`POST /api/comparisons/{uuid}/cart-optimization/`
- 删除方案：`DELETE /api/comparison-items/{id}/`
- 执行计算：`POST /api/comparisons/{uuid}/calculate/`
- 获取 / 重命名 / 删除清单：`GET` / `PATCH` / `DELETE /api/comparisons/{uuid}/`
- 历史记录：`GET /api/comparisons/history/`

## 验证（2026-12-25）

使用 Node.js 22.22.2 / npm 10.9.7：

```powershell
npm ci
npm run typecheck   # vue-tsc --noEmit，通过
npm run build       # vue-tsc --noEmit && vite build，通过
```

构建产物：1652 modules，`dist/assets/index-*.js` 487.17 kB（gzip 167.29 kB）、CSS 130.32 kB（gzip 19.50 kB），无 chunk 体积告警。Element Plus 已改为在 `src/main.ts` 按需注册组件并引入对应组件样式（仅保留实际使用的 15 个组件）；优惠券编辑器已抽取为 `src/components/CouponEditor.vue`，新增与编辑弹窗共用。

## 当前已知限制

1. 商品链接解析主要检查用户输入的 URL 字符串和分享文案；不抓取平台页面、不展开淘宝/京东短链、不抓取实时售价。例外：拼多多分享码链接（`?ps=`）由后端读取一次重定向响应头以取得商品编号。
2. 商品标题、SKU、规格、售价和优惠资格由用户核对填写。
3. 比较项更新接口只支持修改价格、数量、运费和优惠；修改商品标题或规格需删除后重新添加。
4. 多优惠组合要求用户明确确认资格和叠加关系；凑单只分析用户手动提供的候选商品，不自动搜索平台商品。暂不支持跨店满减分摊和自动下单。
5. Token 存于 localStorage 且无自动过期，仅适合本地 MVP，不得直接部署到公网。
6. `src/App.vue` 仍为单文件实现（约 770 行，含认证、添加、编辑、结果、凑单、历史等页面），尚未引入 vue-router 与更细的组件拆分。
