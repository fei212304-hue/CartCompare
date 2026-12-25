# 第三阶段：Vue 前端与 Django API 联调状态

## 已实现

- Vue 3 + TypeScript + Vite + Element Plus 工程骨架。
- Vite `/api` 代理，默认指向 `http://127.0.0.1:8000`。
- 链接解析调用 `POST /api/links/parse/`。
- 按需创建比较清单，保存当前 session UUID。
- 商品方案新增、查询、编辑价格与优惠、删除。
- 调用后端 `calculate` 接口，展示支付金额和单位成本排名。
- 历史清单读取和重新载入。
- 前端错误提示、空状态、表单验证与响应式布局。

## 本次静态检查

- `package.json` 与 `tsconfig.json` JSON 格式检查通过。
- TypeScript 文件及 Vue `<script setup>` 代码使用 TypeScript transpileModule 进行语法转译检查，通过。
- 后端纯业务单元测试：17 项通过。
- 未执行 `npm install`、`vue-tsc` 完整类型检查和 `vite build`：执行环境无法访问 npm registry，依赖未安装。
- 未执行 Django API 集成测试：当前执行环境没有安装 Django / DRF。

## 已知前后端限制

- 后端 `ComparisonItemUpdateSerializer` 只允许修改价格、购买数量、运费及优惠信息。前端因此不提供已保存方案的商品标题/SKU 规格就地修改；若规格录错，应删除后重新添加。
- 后端当前 `AllowAny`，没有用户认证和对象权限。仅限本地单用户开发。
- 当前链接解析为纯字符串解析，不会获得商品标题、SKU 实时价格。

## 本地联调验收清单

1. 启动 Django 后端并访问 `/api/links/parse/`。
2. 启动 Vite 前端，确认开发代理可访问后端。
3. 粘贴京东 `item.jd.com/{sku}.html` 链接，确认平台和 SKU 提取。
4. 填写商品名、规格、售价，添加至少两个商品方案。
5. 修改其中一项运费或优惠并保存。
6. 计算结果，检查支付排名、单位成本和服务端 disclaimer。
7. 刷新页面，检查当前比较清单恢复。
8. 打开历史记录，载入一个旧清单并重新计算。
