# 安全与数据策略

## 已实现

- API 使用 DRF TokenAuthentication；除注册、登录和链接解析外，默认要求认证。
- 比价清单、比较项和商品查询均按当前用户过滤，防止通过猜测 UUID 或 ID 访问其他用户的数据。
- 注册时执行 Django 密码校验，密码至少 10 个字符；登录（`login` scope，20/hour）和注册（`register` scope，10/hour）分别限流，按 IP 计数。
- 商品链接解析器只解析字符串，不执行网络请求、不跟随重定向、不读取 Cookie。
- 用户提交的商品链接不会被后端直接请求，避免 SSRF。
- 价格来源和是否确认价格分别记录；客户端只能提交 `user_input` / `checkout_page` / `estimated`，`official_api` 保留给后端授权数据导入（当前尚未开放写入），防止用户把手工录入标成官方数据。
- 优惠券未勾选"确认符合资格"时不会计入折扣。
- 包邮门槛可选择按优惠前或优惠后商品金额计算；`null` 表示不启用包邮规则，`0` 表示无门槛包邮。
- 删除商品或用户不会触发 `ProtectedError`：比较项对商品规格使用 `SET_NULL` 并保留标题/平台/商品ID/SKU/规格/净含量快照，删除后仍可计算。
- 生产配置收紧：`DEBUG=False` 时强制校验 `DJANGO_SECRET_KEY`（拒绝空值和示例占位值）；`BrowsableAPIRenderer` 仅 DEBUG 开启；已配置 `STATIC_ROOT`；`DJANGO_TRUST_PROXY_SSL=True` 时启用 `SECURE_PROXY_SSL_HEADER`。
- DRF 默认 `Token` 为每用户一个：多端登录共用同一 Token，登出会失效全部设备。该行为已在 README 说明。

## 尚未完成 / 公开部署前必须完成

- 将 Token 存储由浏览器 localStorage 改为更稳妥的 HTTPS-only、HttpOnly、Secure、SameSite Cookie 方案或有过期/轮换机制的短期访问令牌；当前 Token 无自动过期机制。
- 为生产环境配置强随机 `DJANGO_SECRET_KEY`、`DEBUG=False`、正式 ALLOWED_HOSTS、HTTPS、反向代理和生产数据库。
- 为注册增加邮箱验证、密码重置、账号删除与隐私政策。
- 对账户、比较历史和商品 URL 保存期限作出清晰说明，并支持用户删除数据。
- 使用 HTTPS，配置备份、日志脱敏、监控和依赖漏洞扫描。
- 增加更严格的 IP/用户限流、异常登录监测和 token 撤销策略。
- 对 CORS 使用明确白名单；不要启用通配符来源。

## 价格准确性

商品 API 数据、用户手动售价和平台结算价具有不同可信程度。官方接口数据也可能不包含特定用户优惠或配送地区费用。结果展示必须说明来源、确认状态和采集时间；价格计算是估算，不替代平台最终结算页。

## 数据迁移说明

本次 0002 迁移为既有商品和比较清单增加 nullable `owner`。历史数据库中迁移前的记录不会自动归属给任何用户；为避免把用户数据错误地分配给新账户，这些无主记录不会出现在用户列表中。若你已经在旧版本保存过数据，应在迁移前备份并根据实际使用者做人工归属。
