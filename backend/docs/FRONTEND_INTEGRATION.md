# Vue 前端接入后端（下一步）

## Vite 开发代理

在 Vue 项目的 `vite.config.ts` 中配置（按现有配置合并）：

```ts
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
})
```

## 前端请求顺序

1. `POST /api/links/parse/`：提交商品链接或分享文案，得到平台和商品编号。
2. 前端要求用户确认商品名称、SKU、售价、净含量和优惠资格。
3. `POST /api/comparisons/`：创建一轮比较清单，保存返回的 UUID。
4. 对每一个商品方案调用 `POST /api/comparisons/{uuid}/items/`。
5. `POST /api/comparisons/{uuid}/calculate/`：读取结果并展示总支付和单位成本排名。
6. 用户修改单项价格或优惠时，调用 `PATCH /api/comparison-items/{id}/`，然后重新计算。
7. `GET /api/comparisons/{uuid}/` 可用于刷新页面后恢复当前清单。

## 重要字段映射

- 前端平台显示名称需映射为 API 代码：淘宝 `taobao`、天猫 `tmall`、京东 `jd`、拼多多 `pdd`。
- 链接解析返回 `parsed` 只意味着平台和商品编号已识别；创建 Product 时，若标题、SKU、价格尚未从授权数据源取得，`parse_status` 应设为 `needs_confirmation`，`confirmed` 应为 `false`。
- `variant.package_amount` 表示一个内包装含量；`variant.units_per_package` 表示一个 SKU 含多少个内包装。
- `unit_price` 表示一个可售 SKU 的价格，不是每克/每毫升单价。
- `promotion_value` 对 `percent` 类型表示减价百分比，例如 `10` 表示减价10%。

## MVP 暂不支持

跨商品凑单、优惠叠加、互斥券自动求解、平台账户登录、实时价格抓取、自动下单。
