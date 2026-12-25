# CartCompare Phase 5 Release Notes

## 本阶段新增

- 单个比较项支持最多 12 条额外优惠规则。
- 多优惠规则组合引擎：仅计算已确认资格的优惠；多券组合要求所有被选优惠明确允许叠加；同一互斥组最多选一条；支持按优先级执行及优惠前/前序优惠后门槛口径。
- 满减凑单分析：只使用用户明确输入的候选商品；最多 20 种候选商品、每种最多 10 件、加购预算最高 500 元。
- 以整数分进行凑单有界背包计算，减少浮点误差。
- 前端新增多优惠规则编辑器、已应用优惠明细和满减凑单分析面板。
- 新增优惠资格确认、折扣封顶、候选商品实用度评分等输入约束。

## API

- `GET /api/comparison-items/{id}/promotions/`
- `PUT /api/comparison-items/{id}/promotions/`
- `POST /api/comparisons/{session_id}/cart-optimization/`

请求字段和返回示例见 `backend/docs/API_EXAMPLES.md`。

## 自动化验证

已执行并通过 43 项纯 Python 自动化测试，命令：

```bash
cd backend
PYTHONPATH=. python -m unittest tests.test_link_parser tests.test_price_engine tests.test_promotion_engine tests.test_cart_optimizer apps.providers.tests -v
```

此外，后端 Python 文件已通过 `compileall`；Vue `App.vue` 的 `<script setup>` 使用项目类型定义进行了 TypeScript 静态检查，模板标签结构检查通过。

## 尚未完成/尚未验证

- 当前构建环境不能访问 npm registry，未能安装依赖，因此 `vue-tsc` / Vite 生产构建尚未执行。
- 当前环境没有 Django 运行依赖，Django 数据库迁移与 API 集成测试尚未执行。
- 淘宝/天猫、京东、拼多多的真实商品查询仍受平台开发者资质和接口授权限制；不通过未授权爬虫替代。
- 凑单只基于用户录入的候选商品与活动条件，不自动搜索商品，也不支持跨店铺凑单、复杂券分摊或平台红包规则。

## 上线前事项

- 安装依赖后运行 `python manage.py check`、`python manage.py migrate`、`python manage.py test`、`npm run typecheck` 和 `npm run build`。
- 完成 Token 过期/刷新策略、部署环境 HTTPS、密钥管理、限流、CORS/CSRF 等安全配置。
- 在公开发布前补充并审查 LICENSE、平台 API 使用条款及隐私政策。
