<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from './api/client'
import type { CurrentUser } from './api/client'
import type {
  CalculationResponse,
  ComparisonItem,
  ComparisonSession,
  ParseResult,
  Platform,
  ProductDraft,
  PromotionType,
  Unit,
  PromotionDraft,
  AddOnCandidateDraft,
  CartOptimizationResponse,
} from './types'

const authenticated = ref(Boolean(api.getToken()))
const authMode = ref<'login' | 'register'>('login')
const authBusy = ref(false)
const authForm = reactive({ username: '', email: '', password: '' })
const currentUser = ref<CurrentUser | null>(null)
const authError = ref('')
const page = ref<'compare' | 'items' | 'results' | 'history'>('compare')
const linkText = ref('')
const sessionName = ref('我的比价清单')
const sessionId = ref<string | null>(localStorage.getItem('cartcompare_current_session'))
const currentSession = ref<ComparisonSession | null>(null)
const history = ref<ComparisonSession[]>([])
const results = ref<CalculationResponse | null>(null)
const loading = ref(false)
const parsing = ref(false)
const providerLookupBusy = ref(false)
const providerLookupMessage = ref('')
const providerLookupData = ref('')
const calculating = ref(false)
const formVisible = ref(false)
const editVisible = ref(false)
const parseMessage = ref('')
const parseStatus = ref<'success' | 'warning' | 'info' | 'error'>('info')
const activeItem = ref<ComparisonItem | null>(null)
const additionalPromotions = ref<PromotionDraft[]>([])
const editPromotions = ref<PromotionDraft[]>([])
const optimizerBusy = ref(false)
const optimizerResult = ref<CartOptimizationResponse | null>(null)
const optimizerCandidates = ref<AddOnCandidateDraft[]>([
  { name: '', unit_price: 0, max_quantity: 1, utility_score: 3 },
])
const optimizerForm = reactive({ item_id: 0, base_subtotal: 0, threshold: 100, threshold_discount: 20, promotion_eligible: false, max_additional_spend: 50 })

const platformLabels: Record<Platform, string> = {
  taobao: '淘宝', tmall: '天猫', jd: '京东', pdd: '拼多多', manual: '手动录入',
}
const unitLabels: Record<Unit, string> = {
  g: '克（g）', kg: '千克（kg）', ml: '毫升（ml）', L: '升（L）', piece: '件',
}
const promotionLabels: Record<PromotionType, string> = {
  none: '无优惠', fixed: '直接减金额', threshold: '满额减', percent: '百分比折扣',
}

function blankDraft(): ProductDraft {
  return {
    url: '', platform: 'manual', external_product_id: '', title: '', sku_id: '',
    spec_text: '', package_amount: 1, package_unit: 'piece', units_per_package: 1,
    unit_price: 0, purchase_quantity: 1, shipping_fee: 0, free_shipping_threshold: null, free_shipping_basis: 'before_discount',
    other_fees: 0, promotion_type: 'none', promotion_threshold: 0,
    promotion_value: 0, promotion_max_discount: null, promotion_note: '', promotion_eligible: false,
    price_source: 'user_input', price_confirmed: false,
  }
}
function blankPromotion(): PromotionDraft {
  return {
    name: '新增优惠券', promotion_type: 'fixed', threshold: 0, value: 0,
    max_discount: null, eligible: false, stackable: false, exclusive_group: '',
    threshold_basis: 'original_subtotal', priority: 100, note: '',
  }
}
function addPromotion(target: 'create' | 'edit') {
  ;(target === 'create' ? additionalPromotions : editPromotions).value.push(blankPromotion())
}
function removePromotion(target: 'create' | 'edit', index: number) {
  ;(target === 'create' ? additionalPromotions : editPromotions).value.splice(index, 1)
}
function addOptimizerCandidate() {
  optimizerCandidates.value.push({ name: '', unit_price: 0, max_quantity: 1, utility_score: 3 })
}
function removeOptimizerCandidate(index: number) {
  optimizerCandidates.value.splice(index, 1)
}
function onOptimizerItemChange(itemId: number) {
  const item = items.value.find((row) => row.id === itemId)
  if (item) optimizerForm.base_subtotal = Number(item.unit_price) * item.purchase_quantity
  optimizerResult.value = null
}
const draft = reactive<ProductDraft>(blankDraft())
const editDraft = reactive({
  unit_price: 0, purchase_quantity: 1, shipping_fee: 0,
  free_shipping_threshold: null as number | null, free_shipping_basis: 'before_discount' as 'before_discount' | 'after_discount', other_fees: 0,
  promotion_type: 'none' as PromotionType, promotion_threshold: 0,
  promotion_value: 0, promotion_max_discount: null as number | null,
  promotion_note: '', promotion_eligible: false, price_source: 'user_input' as 'user_input' | 'checkout_page' | 'estimated', price_confirmed: false,
})

const items = computed(() => currentSession.value?.items ?? [])
const canCalculate = computed(() => items.value.length >= 2)
const totalItems = computed(() => items.value.length)
const readyItems = computed(() => items.value.filter((item) => Number(item.unit_price) > 0).length)

function money(value: string | number | null | undefined): string {
  const parsed = Number(value ?? 0)
  return `¥${Number.isFinite(parsed) ? parsed.toFixed(2) : '0.00'}`
}
function platformClass(platform: Platform): string {
  return `platform-${platform}`
}
function platformLabel(platform: Platform | string): string {
  return platformLabels[platform as Platform] || String(platform || '未知平台')
}
function displayUnit(item: ComparisonItem): string {
  const unit = item.package_unit_snapshot
  if (unit === 'g' || unit === 'kg') return '每100g'
  if (unit === 'ml' || unit === 'L') return '每100ml'
  return '每件'
}
function explainError(error: unknown): string {
  return error instanceof Error ? error.message : '发生未知错误，请检查后端服务。'
}
function resultById(id: number) {
  return results.value?.results.find((result) => result.item_id === id)
}
function promotionNames(promotions: Array<{ name: string }> | undefined): string {
  return (promotions || []).map((promotion) => promotion.name).join(' + ')
}
function sessionSummary(record: ComparisonSession): string {
  return record.items.slice(0, 3).map((item) => `${platformLabels[item.platform]} ${item.product_title}`).join(' / ')
}

async function refreshSession() {
  if (!sessionId.value) return
  try {
    currentSession.value = await api.getSession(sessionId.value)
    sessionName.value = currentSession.value.name
    localStorage.setItem('cartcompare_current_session', sessionId.value)
  } catch (error) {
    currentSession.value = null
    sessionId.value = null
    localStorage.removeItem('cartcompare_current_session')
    ElMessage.warning(`未能恢复上次比较清单：${explainError(error)}`)
  }
}

async function ensureSession(): Promise<string> {
  if (sessionId.value) return sessionId.value
  const created = await api.createSession(sessionName.value.trim() || '我的比价清单')
  sessionId.value = created.id
  localStorage.setItem('cartcompare_current_session', created.id)
  currentSession.value = { ...created, calculated_at: null, items: [] }
  return created.id
}

function openManualDraft() {
  Object.assign(draft, blankDraft())
  additionalPromotions.value = []
  parseMessage.value = '手动录入模式。商品信息、SKU、售价和优惠条件由你填写。'
  providerLookupMessage.value = ''
  parseStatus.value = 'info'
  formVisible.value = true
}

async function parseLink() {
  const raw = linkText.value.trim()
  if (!raw) {
    ElMessage.warning('请先粘贴商品链接或分享文案。')
    return
  }
  parsing.value = true
  try {
    const parsed = await api.parseLink(raw, raw)
    applyParseResult(parsed, raw)
    formVisible.value = true
  } catch (error) {
    ElMessage.error(`链接解析请求失败：${explainError(error)}`)
  } finally {
    parsing.value = false
  }
}

function applyParseResult(parsed: ParseResult, raw: string) {
  Object.assign(draft, blankDraft())
  additionalPromotions.value = []
  providerLookupMessage.value = ''
  providerLookupData.value = ''
  draft.url = parsed.canonical_url || raw.match(/https?:\/\/[^\s，。]+/i)?.[0] || ''
  draft.platform = parsed.platform || 'manual'
  draft.external_product_id = parsed.product_id || ''
  draft.sku_id = parsed.sku_id || ''
  draft.spec_text = ''
  if (parsed.status === 'parsed') {
    parseStatus.value = 'success'
    parseMessage.value = `${platformLabels[draft.platform]}链接已识别，商品编号：${parsed.product_id}。商品名称、SKU 规格和价格仍需确认。`
  } else if (parsed.status === 'needs_resolution') {
    parseStatus.value = 'warning'
    parseMessage.value = parsed.message
  } else if (parsed.status === 'needs_confirmation') {
    parseStatus.value = 'warning'
    parseMessage.value = parsed.message
  } else {
    parseStatus.value = 'warning'
    parseMessage.value = `${parsed.message} 可以切换为手动录入继续比较。`
    draft.platform = parsed.platform || 'manual'
  }
}

async function lookupTaobaoOfficial() {
  if (!draft.url || !['taobao', 'tmall'].includes(draft.platform)) {
    ElMessage.warning('请先识别一条淘宝或天猫商品详情链接。')
    return
  }
  providerLookupBusy.value = true
  providerLookupMessage.value = ''
  try {
    const result = await api.lookupTaobaoItem(draft.url)
    providerLookupMessage.value = `${result.message} 数据获取时间：${new Date(result.fetched_at).toLocaleString('zh-CN')}。请继续核对 SKU、规格和价格。`
    providerLookupData.value = JSON.stringify(result.data, null, 2).slice(0, 12000)
    parseStatus.value = 'success'
  } catch (error) {
    providerLookupMessage.value = `官方接口暂不可用：${explainError(error)}。仍可手动补全商品资料。`
    providerLookupData.value = ''
    parseStatus.value = 'warning'
  } finally {
    providerLookupBusy.value = false
  }
}

async function addDraft() {
  if (!draft.title.trim()) {
    ElMessage.warning('请填写商品名称。')
    return
  }
  if (!draft.spec_text.trim()) {
    ElMessage.warning('请填写 SKU 规格描述，例如 500g × 2 袋。')
    return
  }
  if (!(draft.unit_price > 0) || draft.unit_price === null) {
    ElMessage.warning('请填写有效商品售价。')
    return
  }
  if (!(draft.package_amount > 0) || !(draft.units_per_package > 0) || !(draft.purchase_quantity >= 1)) {
    ElMessage.warning('商品净含量、包装数量和购买数量必须大于0。')
    return
  }
  loading.value = true
  try {
    const id = await ensureSession()
    await api.addItem(id, { ...draft, title: draft.title.trim(), spec_text: draft.spec_text.trim() }, additionalPromotions.value)
    await refreshSession()
    results.value = null
    formVisible.value = false
    linkText.value = ''
    ElMessage.success('商品方案已保存到比较清单。')
  } catch (error) {
    ElMessage.error(`保存商品失败：${explainError(error)}`)
  } finally {
    loading.value = false
  }
}

async function removeItem(item: ComparisonItem) {
  try {
    await ElMessageBox.confirm(`确定删除“${item.product_title}”这个比较方案吗？`, '删除商品方案', {
      confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning',
    })
    await api.deleteItem(item.id)
    await refreshSession()
    results.value = null
    ElMessage.success('商品方案已删除。')
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') ElMessage.error(explainError(error))
  }
}

function startEdit(item: ComparisonItem) {
  activeItem.value = item
  Object.assign(editDraft, {
    unit_price: Number(item.unit_price),
    purchase_quantity: item.purchase_quantity,
    shipping_fee: Number(item.shipping_fee),
    free_shipping_threshold: item.free_shipping_threshold === null ? null : Number(item.free_shipping_threshold),
    free_shipping_basis: item.free_shipping_basis,
    other_fees: Number(item.other_fees),
    promotion_type: item.promotion_type,
    promotion_threshold: Number(item.promotion_threshold),
    promotion_value: Number(item.promotion_value),
    promotion_max_discount: item.promotion_max_discount === null ? null : Number(item.promotion_max_discount),
    promotion_note: item.promotion_note || '',
    promotion_eligible: item.promotion_eligible, price_source: item.price_source === 'official_api' ? 'user_input' : item.price_source,
    price_confirmed: item.price_confirmed,
  })
  editPromotions.value = (item.promotions || []).map((promotion) => ({
    name: promotion.name, promotion_type: promotion.promotion_type, threshold: Number(promotion.threshold),
    value: Number(promotion.value), max_discount: promotion.max_discount === null ? null : Number(promotion.max_discount),
    eligible: promotion.eligible, stackable: promotion.stackable, exclusive_group: promotion.exclusive_group,
    threshold_basis: promotion.threshold_basis, priority: promotion.priority, note: promotion.note,
  }))
  editVisible.value = true
}

async function saveEdit() {
  if (!activeItem.value) return
  loading.value = true
  try {
    const payload = {
      ...editDraft,
      unit_price: String(editDraft.unit_price),
      shipping_fee: String(editDraft.shipping_fee),
      free_shipping_threshold: editDraft.free_shipping_threshold === null ? null : String(editDraft.free_shipping_threshold),
      free_shipping_basis: editDraft.free_shipping_basis,
      other_fees: String(editDraft.other_fees),
      promotion_threshold: String(editDraft.promotion_threshold),
      promotion_value: String(editDraft.promotion_value),
      promotion_max_discount: editDraft.promotion_max_discount === null ? null : String(editDraft.promotion_max_discount),
      promotion_eligible: editDraft.promotion_eligible, price_source: editDraft.price_source, price_confirmed: editDraft.price_confirmed,
    }
    await api.updateItem(activeItem.value.id, payload)
    await api.replacePromotions(activeItem.value.id, editPromotions.value)
    await refreshSession()
    results.value = null
    editVisible.value = false
    ElMessage.success('商品方案已更新。')
  } catch (error) {
    ElMessage.error(`更新失败：${explainError(error)}`)
  } finally {
    loading.value = false
  }
}

async function calculate() {
  if (!sessionId.value || !canCalculate.value) {
    ElMessage.warning('至少添加两个商品方案后才能比较。')
    return
  }
  calculating.value = true
  try {
    results.value = await api.calculate(sessionId.value)
    optimizerResult.value = null
    if (items.value.length && !items.value.some((item) => item.id === optimizerForm.item_id)) {
      optimizerForm.item_id = items.value[0].id
      onOptimizerItemChange(optimizerForm.item_id)
    }
    page.value = 'results'
  } catch (error) {
    ElMessage.error(`计算失败：${explainError(error)}`)
  } finally {
    calculating.value = false
  }
}

async function runCartOptimization() {
  if (!sessionId.value) { ElMessage.warning('请先创建比较清单。'); return }
  if (!optimizerForm.item_id) { ElMessage.warning('请选择一个店铺商品方案。'); return }
  if (!optimizerForm.promotion_eligible) { ElMessage.warning('请先确认当前账号有资格使用这条满减优惠。'); return }
  const candidates = optimizerCandidates.value.filter((candidate) => candidate.name.trim() && candidate.unit_price > 0)
  if (!candidates.length) { ElMessage.warning('请至少填写一个你确实考虑购买的候选商品。'); return }
  optimizerBusy.value = true
  optimizerResult.value = null
  try {
    optimizerResult.value = await api.optimizeCart(sessionId.value, {
      item_id: optimizerForm.item_id,
      base_subtotal: String(optimizerForm.base_subtotal),
      threshold: String(optimizerForm.threshold),
      threshold_discount: String(optimizerForm.threshold_discount),
      promotion_eligible: optimizerForm.promotion_eligible,
      max_additional_spend: String(optimizerForm.max_additional_spend),
      candidates,
    })
  } catch (error) {
    ElMessage.error(`凑单分析失败：${explainError(error)}`)
  } finally {
    optimizerBusy.value = false
  }
}

async function loadHistory() {
  try {
    history.value = await api.getHistory()
  } catch (error) {
    ElMessage.error(`读取历史记录失败：${explainError(error)}`)
  }
}

async function openHistory(session: ComparisonSession) {
  sessionId.value = session.id
  localStorage.setItem('cartcompare_current_session', session.id)
  await refreshSession()
  results.value = null
  page.value = 'compare'
}

async function renameSessionPrompt(record: ComparisonSession) {
  try {
    const result = await ElMessageBox.prompt('输入新的清单名称', '重命名比较清单', {
      inputValue: record.name,
      inputValidator: (value: string) => Boolean(value && value.trim()) || '清单名称不能为空。',
      confirmButtonText: '保存', cancelButtonText: '取消',
    })
    const name = String(result.value).trim()
    await api.renameSession(record.id, name)
    if (record.id === sessionId.value) {
      sessionName.value = name
      await refreshSession()
    }
    await loadHistory()
    ElMessage.success('清单已重命名。')
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') ElMessage.error(`重命名失败：${explainError(error)}`)
  }
}

async function deleteSessionRecord(record: ComparisonSession) {
  try {
    await ElMessageBox.confirm(
      `确定删除“${record.name}”及其中 ${record.items.length} 个商品方案吗？`, '删除比较清单',
      { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' },
    )
    await api.deleteSession(record.id)
    if (record.id === sessionId.value) {
      sessionId.value = null
      currentSession.value = null
      results.value = null
      sessionName.value = '我的比价清单'
      localStorage.removeItem('cartcompare_current_session')
    }
    await loadHistory()
    ElMessage.success('比较清单已删除。')
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') ElMessage.error(`删除失败：${explainError(error)}`)
  }
}

async function newComparison() {
  try {
    await ElMessageBox.confirm('新建比较清单不会删除之前保存的历史记录。确定继续吗？', '新建比较', {
      confirmButtonText: '新建', cancelButtonText: '取消', type: 'info',
    })
    sessionId.value = null
    currentSession.value = null
    results.value = null
    sessionName.value = '我的比价清单'
    localStorage.removeItem('cartcompare_current_session')
    page.value = 'compare'
    ElMessage.success('已新建空白比较清单。')
  } catch { /* user cancelled */ }
}

function go(to: typeof page.value) {
  page.value = to
  if (to === 'history') loadHistory()
}

async function initializeAccount() {
  if (!api.getToken()) { authenticated.value = false; return }
  try {
    currentUser.value = await api.me()
    authenticated.value = true
    if (sessionId.value) await refreshSession()
  } catch {
    api.clearToken()
    authenticated.value = false
    currentUser.value = null
    sessionId.value = null
    localStorage.removeItem('cartcompare_current_session')
  }
}

async function submitAuth() {
  authError.value = ''
  if (!authForm.username.trim() || !authForm.password) {
    authError.value = '请填写用户名和密码。'
    return
  }
  if (authMode.value === 'register' && authForm.password.length < 10) {
    authError.value = '密码至少需要10个字符。'
    return
  }
  authBusy.value = true
  try {
    const result = authMode.value === 'register'
      ? await api.register(authForm.username.trim(), authForm.email.trim(), authForm.password)
      : await api.login(authForm.username.trim(), authForm.password)
    api.setToken(result.token)
    currentUser.value = result.user
    authenticated.value = true
    authForm.password = ''
    ElMessage.success(authMode.value === 'register' ? '账号注册成功。' : '登录成功。')
    await initializeAccount()
  } catch (error) {
    authError.value = explainError(error)
  } finally {
    authBusy.value = false
  }
}

async function logout() {
  try { await api.logout() } catch { api.clearToken() }
  authenticated.value = false
  currentUser.value = null
  sessionId.value = null
  currentSession.value = null
  history.value = []
  results.value = null
  localStorage.removeItem('cartcompare_current_session')
  page.value = 'compare'
}

window.addEventListener('cartcompare-auth-expired', () => {
  authenticated.value = false
  currentUser.value = null
  sessionId.value = null
  currentSession.value = null
  results.value = null
  localStorage.removeItem('cartcompare_current_session')
})

onMounted(async () => {
  await initializeAccount()
})
</script>

<template>
  <div v-if="authenticated" class="app-shell">
    <header class="topbar">
      <div class="brand-lockup">
        <div class="brand-mark">C</div>
        <div><div class="brand-name">CartCompare</div><div class="brand-caption">真实到手价比较工具</div></div>
      </div>
      <div class="topbar-right">
        <el-tag effect="plain" type="success">MVP 联调版</el-tag>
        <span class="connection-dot"></span><span class="muted tiny">{{ currentUser?.username }}</span><el-button text size="small" @click="logout">退出</el-button>
      </div>
    </header>

    <div class="workspace">
      <aside class="sidebar">
        <div class="side-label">工作台</div>
        <button class="nav-button" :class="{ active: page === 'compare' }" @click="go('compare')"><span>⌕</span>开始比较</button>
        <button class="nav-button" :class="{ active: page === 'items' }" @click="go('items')"><span>▦</span>商品方案 <em>{{ totalItems }}</em></button>
        <button class="nav-button" :class="{ active: page === 'results' }" :disabled="!results" @click="go('results')"><span>▤</span>比较结果</button>
        <button class="nav-button" :class="{ active: page === 'history' }" @click="go('history')"><span>◷</span>历史记录</button>
        <div class="sidebar-tip">
          <strong>数据说明</strong>
          <p>目前只解析链接中的平台和商品编号，不抓取实时售价。SKU、价格、优惠资格仍需核验。</p>
        </div>
      </aside>

      <main class="main-content">
        <template v-if="page === 'compare'">
          <div class="page-heading">
            <div><div class="eyebrow">PRICE WORKSPACE</div><h1>比较真实到手价</h1><p>粘贴商品链接，确认规格与价格，再把优惠和运费放进同一套计算规则。</p></div>
            <div class="heading-actions"><el-button @click="newComparison">新建比较</el-button><el-button type="primary" @click="go('items')">查看商品方案</el-button></div>
          </div>

          <div class="intro-grid">
            <section class="panel link-panel">
              <div class="panel-title-row"><div><h2>添加商品链接</h2><p>每行一条链接，也可以粘贴包含商品链接的分享文案。</p></div><span class="panel-symbol">↗</span></div>
              <el-input v-model="linkText" type="textarea" :rows="4" resize="none" placeholder="https://item.jd.com/100012345678.html&#10;粘贴淘宝、天猫、京东或拼多多商品详情链接" />
              <div class="platform-badges"><span class="platform-badge taobao">淘宝 / 天猫</span><span class="platform-badge jd">京东</span><span class="platform-badge pdd">拼多多</span></div>
              <div class="row-actions"><el-button type="primary" :loading="parsing" @click="parseLink">识别商品链接</el-button><el-button @click="openManualDraft">手动添加商品</el-button></div>
              <div class="micro-hint">识别成功不代表已经获取实时价格。系统会要求你核对 SKU、规格和售价。</div>
            </section>
            <section class="panel guidance-panel">
              <h2>识别流程说明</h2><p class="panel-subtitle">自动识别失败，也可以继续完成比较。</p>
              <div class="guidance-item"><span class="guidance-icon blue">⌕</span><div><strong>链接解析</strong><p>识别平台、商品链接和可提取的商品编号。</p></div></div>
              <div class="guidance-item"><span class="guidance-icon green">✓</span><div><strong>信息确认</strong><p>补充实际 SKU、商品售价、包装净含量。</p></div></div>
              <div class="guidance-item"><span class="guidance-icon amber">￥</span><div><strong>规则计算</strong><p>按当前填写的优惠资格、运费和包邮条件计算。</p></div></div>
            </section>
          </div>

          <div class="section-heading"><div><h2>当前比较清单</h2><p>每个方案代表一个店铺商品 SKU 和一组优惠条件。</p></div><el-tag effect="plain">{{ totalItems }} 个方案</el-tag></div>
          <div v-if="!items.length" class="empty-panel"><div class="empty-icon">▦</div><strong>还没有商品方案</strong><p>先粘贴一个商品链接，或手动添加商品信息开始比较。</p><el-button type="primary" plain @click="openManualDraft">添加第一个商品</el-button></div>
          <div v-else class="offer-list">
            <article v-for="item in items" :key="item.id" class="offer-card">
              <div class="offer-left"><div class="store-mark" :class="platformClass(item.platform)">{{ platformLabels[item.platform] }}</div><div class="offer-info"><strong>{{ item.product_title }}</strong><span>{{ item.spec_text || '规格待确认' }} · SKU {{ item.sku_id || '未提供' }}</span></div></div>
              <div class="offer-price"><strong>{{ money(item.unit_price) }}</strong><span>单个 SKU 售价</span></div>
              <div class="offer-actions"><el-button text type="primary" @click="startEdit(item)">编辑费用</el-button><el-button text type="danger" @click="removeItem(item)">删除</el-button></div>
            </article>
            <div class="compare-footer"><span>已填写价格 {{ readyItems }} / {{ totalItems }} · 至少需要两个方案</span><el-button type="primary" :disabled="!canCalculate" :loading="calculating" @click="calculate">计算并查看结果 →</el-button></div>
          </div>
        </template>

        <template v-else-if="page === 'items'">
          <div class="page-heading"><div><div class="eyebrow">PRODUCT OPTIONS</div><h1>商品方案</h1><p>确认每个 SKU 的规格、购买数量、售价及优惠条件。</p></div><el-button type="primary" @click="go('compare')">添加商品链接</el-button></div>
          <div class="summary-strip"><div><span>商品方案</span><strong>{{ totalItems }}</strong></div><div><span>已填写售价</span><strong>{{ readyItems }}</strong></div><div><span>待补充售价</span><strong>{{ totalItems - readyItems }}</strong></div></div>
          <div v-if="!items.length" class="empty-panel"><div class="empty-icon">▦</div><strong>暂无商品方案</strong><p>返回开始比较，添加商品链接或手动录入。</p><el-button type="primary" @click="go('compare')">返回添加</el-button></div>
          <div v-else class="offer-list">
            <article v-for="item in items" :key="item.id" class="detail-card">
              <div class="detail-card-head"><div><div class="row-inline"><span class="store-mark" :class="platformClass(item.platform)">{{ platformLabels[item.platform] }}</span><el-tag size="small" effect="plain" type="success">已保存</el-tag></div><h3>{{ item.product_title }}</h3><p>{{ item.spec_text }} · {{ item.product_id || '无商品编号' }}</p></div><strong class="large-price">{{ money(item.unit_price) }}</strong></div>
              <div class="detail-metrics"><div><span>购买数量</span><b>{{ item.purchase_quantity }}</b></div><div><span>单位规格</span><b>{{ item.package_amount_snapshot }} {{ unitLabels[item.package_unit_snapshot] }}</b></div><div><span>优惠方式</span><b>{{ promotionLabels[item.promotion_type] }}</b></div><div><span>运费</span><b>{{ money(item.shipping_fee) }}</b></div></div>
              <div class="detail-actions"><el-button size="small" @click="startEdit(item)">编辑价格与优惠</el-button><el-button size="small" type="danger" plain @click="removeItem(item)">删除方案</el-button></div>
            </article>
          </div>
        </template>

        <template v-else-if="page === 'results'">
          <div class="page-heading"><div><div class="eyebrow">COMPARISON REPORT</div><h1>比较结果</h1><p>按预计支付金额排序，同时单独比较标准化单位成本。</p></div><div class="heading-actions"><el-button @click="go('items')">返回编辑</el-button><el-button type="primary" :loading="calculating" @click="calculate">重新计算</el-button></div></div>
          <template v-if="results">
            <div class="result-highlights">
              <div class="highlight-card"><span>最低预计支付</span><strong>{{ money(resultById(results.lowest_payment_item_id)?.total) }}</strong><small>{{ resultById(results.lowest_payment_item_id)?.product_title }}</small></div>
              <div class="highlight-card highlight-green"><span>最低单位成本</span><strong>{{ money(resultById(results.lowest_unit_cost_item_id)?.unit_cost) }}</strong><small>{{ resultById(results.lowest_unit_cost_item_id)?.unit_label }}</small></div>
              <div class="highlight-card"><span>参与比较方案</span><strong>{{ results.results.length }}</strong><small>人民币 CNY · 当前填写条件</small></div>
            </div>
            <section class="panel table-panel"><div class="section-heading compact"><div><h2>方案对比</h2><p>最低支付和最低单位成本可能不是同一方案。</p></div><el-tag type="info" effect="plain">服务端计算</el-tag></div>
              <el-table :data="results.results" stripe style="width: 100%" :default-sort="{ prop: 'payment_rank', order: 'ascending' }">
                <el-table-column label="排名" width="78"><template #default="scope"><span class="rank-number">{{ scope.row.payment_rank }}</span></template></el-table-column>
                <el-table-column label="商品 / 平台" min-width="210"><template #default="scope"><strong>{{ scope.row.product_title }}</strong><div class="muted tiny">{{ platformLabel(scope.row.platform) }} · {{ scope.row.sku_id || 'SKU 未记录' }} · {{ scope.row.price_confirmed ? '价格已核对' : '价格待核对' }}</div></template></el-table-column>
                <el-table-column label="商品金额" width="115"><template #default="scope">{{ money(scope.row.subtotal) }}</template></el-table-column>
                <el-table-column label="优惠" width="130"><template #default="scope"><span class="discount-text">-{{ money(scope.row.discount) }}</span><div v-if="scope.row.applied_promotions?.length" class="tiny muted">{{ promotionNames(scope.row.applied_promotions) }}</div></template></el-table-column>
                <el-table-column label="运费" width="95"><template #default="scope">{{ money(scope.row.shipping) }}</template></el-table-column>
                <el-table-column label="预计支付" width="135"><template #default="scope"><strong class="total-price">{{ money(scope.row.total) }}</strong><div v-if="scope.row.item_id === results?.lowest_payment_item_id" class="tiny green-text">最低支付</div></template></el-table-column>
                <el-table-column label="单位成本" width="145"><template #default="scope"><strong>{{ money(scope.row.unit_cost) }}</strong><div class="tiny muted">{{ scope.row.unit_label }}</div><div v-if="scope.row.item_id === results?.lowest_unit_cost_item_id" class="tiny green-text">最低单位成本</div></template></el-table-column>
              </el-table>
            </section>
            <section class="panel optimizer-panel">
              <div class="section-heading compact"><div><h2>满减凑单分析</h2><p>只使用你手动提供的候选商品，寻找达到门槛所需的最低加购金额。</p></div><el-tag type="success" effect="plain">新功能</el-tag></div>
              <div class="form-grid optimizer-grid">
                <el-form-item label="店铺商品方案"><el-select v-model="optimizerForm.item_id" @change="onOptimizerItemChange"><el-option v-for="item in items" :key="item.id" :label="`${platformLabels[item.platform]} · ${item.product_title}`" :value="item.id" /></el-select></el-form-item>
                <el-form-item label="当前购物车商品金额（元）"><el-input-number v-model="optimizerForm.base_subtotal" :min="0" :precision="2" /></el-form-item>
                <el-form-item label="满减门槛（元）"><el-input-number v-model="optimizerForm.threshold" :min="0.01" :precision="2" /></el-form-item>
                <el-form-item label="达到门槛可减（元）"><el-input-number v-model="optimizerForm.threshold_discount" :min="0.01" :precision="2" /></el-form-item>
                <el-form-item label="优惠资格"><el-checkbox v-model="optimizerForm.promotion_eligible">我已确认当前账号符合使用条件</el-checkbox></el-form-item>
                <el-form-item label="最高加购预算（元）"><el-input-number v-model="optimizerForm.max_additional_spend" :min="0" :max="500" :precision="2" /></el-form-item>
              </div>
              <div class="section-heading compact"><div><h3>你确实需要的候选商品</h3><p>请手动填写同店商品及其价格；实用程度用于相同加购金额时的排序。</p></div><el-button size="small" @click="addOptimizerCandidate">添加候选商品</el-button></div>
              <div v-for="(candidate, index) in optimizerCandidates" :key="index" class="candidate-row">
                <el-input v-model="candidate.name" placeholder="商品名称" />
                <el-input-number v-model="candidate.unit_price" :min="0" :precision="2" placeholder="单价" />
                <el-input-number v-model="candidate.max_quantity" :min="1" :max="10" :precision="0" />
                <el-select v-model="candidate.utility_score"><el-option v-for="score in [0,1,2,3,4,5]" :key="score" :label="`实用度 ${score}`" :value="score" /></el-select>
                <el-button text type="danger" @click="removeOptimizerCandidate(index)">移除</el-button>
              </div>
              <div class="row-inline optimizer-action"><el-button type="primary" :loading="optimizerBusy" @click="runCartOptimization">计算凑单方案</el-button><span class="muted tiny">最多分析20种候选商品；单项最多10件。</span></div>
              <div v-if="optimizerResult" class="optimizer-result">
                <el-alert :title="optimizerResult.message" :type="optimizerResult.status === 'plans_found' ? 'success' : 'info'" :closable="false" show-icon />
                <div v-if="optimizerResult.status === 'plans_found'" class="plan-grid">
                  <article v-for="(plan, index) in optimizerResult.plans" :key="index" class="plan-card" :class="{ recommended: index === 0 }">
                    <el-tag v-if="index === 0" type="success">最低加购金额</el-tag><div class="plan-price">{{ money(plan.additional_spend) }}</div>
                    <div class="plan-meta">解锁优惠 {{ money(plan.discount_unlocked) }} · 加购后订单 {{ money(plan.estimated_order_total) }}</div>
                    <div v-for="picked in plan.items" :key="picked.name" class="plan-item">{{ picked.name }} × {{ picked.quantity }} <span>{{ money(picked.line_total) }}</span></div>
                    <div class="plan-net">相对当前购物车的净支出变化：{{ money(plan.incremental_net_cost) }}</div>
                  </article>
                </div>
              </div>
              <div class="optimizer-note">注意：达到满减不代表一定省钱。请只添加本来就需要的商品；净支出变化＝加购金额－新增优惠，不包含额外运费、会员条件和其他未输入优惠。</div>
            </section>
            <el-alert class="result-disclaimer" :title="results.disclaimer" type="info" :closable="false" show-icon />
          </template>
          <div v-else class="empty-panel"><div class="empty-icon">▤</div><strong>还没有计算结果</strong><p>先添加至少两个商品方案，再开始比较。</p><el-button type="primary" @click="go('compare')">返回商品清单</el-button></div>
        </template>

        <template v-else>
          <div class="page-heading"><div><div class="eyebrow">SAVED COMPARISONS</div><h1>历史记录</h1><p>服务端保存的比较清单。点击任意记录可继续编辑或重新计算。</p></div><el-button @click="loadHistory">刷新记录</el-button></div>
          <div v-if="!history.length" class="empty-panel"><div class="empty-icon">◷</div><strong>暂无历史比较</strong><p>添加商品并保存到后端后，这里会显示你的比价清单。</p><el-button type="primary" @click="go('compare')">开始比较</el-button></div>
          <div v-else class="history-list">
            <article v-for="record in history" :key="record.id" class="history-card">
              <div class="history-icon">▤</div><div class="history-info"><strong>{{ record.name }}</strong><span>{{ new Date(record.created_at).toLocaleString('zh-CN') }} · {{ record.items.length }} 个商品方案</span><small>{{ sessionSummary(record) }}</small></div><div class="history-actions"><el-button type="primary" plain @click="openHistory(record)">打开清单</el-button><el-button text @click="renameSessionPrompt(record)">重命名</el-button><el-button text type="danger" @click="deleteSessionRecord(record)">删除</el-button></div>
            </article>
          </div>
        </template>

        <footer class="footer-note">CartCompare · 开源购物决策工具 · 计算结果仅供参考，最终金额以电商平台结算页为准</footer>
      </main>
    </div>

    <el-dialog v-model="formVisible" title="确认商品信息" width="min(760px, 94vw)" destroy-on-close>
      <el-alert v-if="parseMessage" :title="parseMessage" :type="parseStatus" :closable="false" show-icon class="dialog-alert" />
      <el-form label-position="top" class="product-form">
        <div class="form-grid">
          <el-form-item label="所属平台"><el-select v-model="draft.platform"><el-option v-for="(label, value) in platformLabels" :key="value" :label="label" :value="value" /></el-select></el-form-item>
          <el-form-item label="商品编号"><el-input v-model="draft.external_product_id" placeholder="解析到的商品 ID / SKU ID" /></el-form-item>
          <el-form-item label="商品名称" class="span-2"><el-input v-model="draft.title" placeholder="填写商品名称，例如：洗衣液补充装" /></el-form-item>
          <el-form-item label="原商品链接" class="span-2"><el-input v-model="draft.url" placeholder="商品详情页链接" /></el-form-item>
          <el-form-item v-if="['taobao', 'tmall'].includes(draft.platform) && draft.external_product_id" class="span-2">
            <div class="row-inline provider-lookup-row">
              <el-button :loading="providerLookupBusy" @click="lookupTaobaoOfficial">尝试淘宝官方接口补全</el-button>
              <span class="muted tiny">需服务端配置 AppKey / AppSecret 并启用接口</span>
            </div>
            <el-alert v-if="providerLookupMessage" :title="providerLookupMessage" :type="parseStatus" :closable="false" show-icon />
            <el-collapse v-if="providerLookupData" class="provider-response">
              <el-collapse-item title="查看官方接口返回字段">
                <pre>{{ providerLookupData }}</pre>
              </el-collapse-item>
            </el-collapse>
          </el-form-item>
          <el-form-item label="SKU ID"><el-input v-model="draft.sku_id" placeholder="可选；以实际选中的规格为准" /></el-form-item>
          <el-form-item label="规格描述"><el-input v-model="draft.spec_text" placeholder="例如：500g × 2袋" /></el-form-item>
          <el-form-item label="每内包装净含量"><el-input-number v-model="draft.package_amount" :min="0.001" :precision="3" :step="10" /></el-form-item>
          <el-form-item label="净含量单位"><el-select v-model="draft.package_unit"><el-option v-for="(label, value) in unitLabels" :key="value" :label="label" :value="value" /></el-select></el-form-item>
          <el-form-item label="每个 SKU 的内包装数"><el-input-number v-model="draft.units_per_package" :min="0.001" :precision="3" /></el-form-item>
          <el-form-item label="SKU 售价（元）"><el-input-number v-model="draft.unit_price" :min="0" :precision="2" :step="1" /></el-form-item>
          <el-form-item label="购买 SKU 数量"><el-input-number v-model="draft.purchase_quantity" :min="1" :precision="0" /></el-form-item>
          <el-form-item label="运费（元）"><el-input-number v-model="draft.shipping_fee" :min="0" :precision="2" /></el-form-item>
          <el-form-item label="满额包邮门槛（元，0=无门槛）"><div class="nullable-number"><el-input-number v-model="draft.free_shipping_threshold" :min="0" :precision="2" /><el-button v-if="draft.free_shipping_threshold !== null" text @click="draft.free_shipping_threshold = null">不启用</el-button></div></el-form-item>
          <el-form-item label="包邮门槛口径"><el-select v-model="draft.free_shipping_basis"><el-option label="优惠前商品金额" value="before_discount" /><el-option label="优惠后商品金额" value="after_discount" /></el-select></el-form-item>
          <el-form-item label="其他费用（元）"><el-input-number v-model="draft.other_fees" :min="0" :precision="2" /></el-form-item>
          <el-form-item label="优惠类型"><el-select v-model="draft.promotion_type"><el-option v-for="(label, value) in promotionLabels" :key="value" :label="label" :value="value" /></el-select></el-form-item>
          <el-form-item label="优惠门槛（元）"><el-input-number v-model="draft.promotion_threshold" :min="0" :precision="2" /></el-form-item>
          <el-form-item :label="draft.promotion_type === 'percent' ? '折扣减价比例（%）' : '优惠金额（元）'"><el-input-number v-model="draft.promotion_value" :min="0" :max="draft.promotion_type === 'percent' ? 100 : undefined" :precision="2" /></el-form-item>
          <el-form-item label="优惠封顶（元）"><div class="nullable-number"><el-input-number v-model="draft.promotion_max_discount" :min="0" :precision="2" /><el-button v-if="draft.promotion_max_discount !== null" text @click="draft.promotion_max_discount = null">不封顶</el-button></div></el-form-item>
          <el-form-item label="优惠资格备注" class="span-2"><el-input v-model="draft.promotion_note" placeholder="例如：需店铺会员、需先领取优惠券；没有则留空" /></el-form-item>
          <el-form-item class="span-2"><el-checkbox v-model="draft.promotion_eligible">我已确认当前账号满足优惠使用条件（未勾选则不计入优惠）</el-checkbox></el-form-item>
          <div class="span-2 coupon-editor">
            <div class="section-heading compact"><div><h3>额外优惠规则（可选）</h3><p>最多添加12条。只有明确确认资格的优惠会参与组合；多券叠加要求每张券都勾选允许叠加。</p></div><el-button size="small" @click="addPromotion('create')">添加优惠券</el-button></div>
            <article v-for="(coupon, index) in additionalPromotions" :key="index" class="coupon-row">
              <div class="coupon-title"><strong>优惠券 {{ index + 1 }}</strong><el-button text type="danger" @click="removePromotion('create', index)">删除</el-button></div>
              <div class="form-grid">
                <el-form-item label="名称"><el-input v-model="coupon.name" /></el-form-item>
                <el-form-item label="类型"><el-select v-model="coupon.promotion_type"><el-option label="直接减金额" value="fixed"/><el-option label="满额减" value="threshold"/><el-option label="百分比折扣" value="percent"/></el-select></el-form-item>
                <el-form-item label="门槛（元）"><el-input-number v-model="coupon.threshold" :min="0" :precision="2"/></el-form-item>
                <el-form-item :label="coupon.promotion_type === 'percent' ? '折扣比例（%）' : '优惠金额（元）'"><el-input-number v-model="coupon.value" :min="0" :max="coupon.promotion_type === 'percent' ? 100 : undefined" :precision="2"/></el-form-item>
                <el-form-item label="优惠封顶（元）"><div class="nullable-number"><el-input-number v-model="coupon.max_discount" :min="0" :precision="2"/><el-button v-if="coupon.max_discount !== null" text @click="coupon.max_discount = null">不封顶</el-button></div></el-form-item>
                <el-form-item label="叠加互斥组"><el-input v-model="coupon.exclusive_group" placeholder="同组最多使用一张"/></el-form-item>
                <el-form-item label="门槛口径"><el-select v-model="coupon.threshold_basis"><el-option label="优惠前金额" value="original_subtotal"/><el-option label="前序优惠后金额" value="remaining_subtotal"/></el-select></el-form-item>
                <el-form-item label="优先级"><el-input-number v-model="coupon.priority" :min="1" :max="999" :precision="0"/></el-form-item>
                <el-form-item class="span-2"><el-checkbox v-model="coupon.eligible">已确认有资格使用</el-checkbox><el-checkbox v-model="coupon.stackable">平台明确允许与其他券叠加</el-checkbox></el-form-item>
                <el-form-item class="span-2" label="资格 / 规则说明"><el-input v-model="coupon.note" placeholder="例如：新用户券、限指定商品"/></el-form-item>
              </div>
            </article>
          </div>
          <el-form-item label="价格来源"><el-select v-model="draft.price_source"><el-option label="用户手动录入" value="user_input" /><el-option label="平台结算页面" value="checkout_page" /><el-option label="预估价格" value="estimated" /></el-select></el-form-item>
          <el-form-item class="span-2"><el-checkbox v-model="draft.price_confirmed">我已核对当前 SKU 的售价与规格</el-checkbox></el-form-item>
        </div>
      </el-form>
      <template #footer><div class="dialog-footer"><el-button @click="formVisible = false">取消</el-button><el-button type="primary" :loading="loading" @click="addDraft">确认并加入比较</el-button></div></template>
    </el-dialog>

    <el-dialog v-model="editVisible" title="编辑价格与优惠" width="min(620px, 94vw)">
      <p class="dialog-intro">{{ activeItem?.product_title }} · {{ activeItem?.spec_text }}<br><span>当前 API 支持修改价格、数量、运费和优惠；商品 SKU 规格请删除后重新添加。</span></p>
      <el-form label-position="top"><div class="form-grid">
        <el-form-item label="SKU 售价（元）"><el-input-number v-model="editDraft.unit_price" :min="0" :precision="2" /></el-form-item>
        <el-form-item label="购买数量"><el-input-number v-model="editDraft.purchase_quantity" :min="1" :precision="0" /></el-form-item>
        <el-form-item label="运费（元）"><el-input-number v-model="editDraft.shipping_fee" :min="0" :precision="2" /></el-form-item>
        <el-form-item label="满额包邮门槛（元，0=无门槛）"><div class="nullable-number"><el-input-number v-model="editDraft.free_shipping_threshold" :min="0" :precision="2" /><el-button v-if="editDraft.free_shipping_threshold !== null" text @click="editDraft.free_shipping_threshold = null">不启用</el-button></div></el-form-item>
        <el-form-item label="包邮门槛口径"><el-select v-model="editDraft.free_shipping_basis"><el-option label="优惠前商品金额" value="before_discount" /><el-option label="优惠后商品金额" value="after_discount" /></el-select></el-form-item>
        <el-form-item label="其他费用（元）"><el-input-number v-model="editDraft.other_fees" :min="0" :precision="2" /></el-form-item>
        <el-form-item label="优惠类型"><el-select v-model="editDraft.promotion_type"><el-option v-for="(label, value) in promotionLabels" :key="value" :label="label" :value="value" /></el-select></el-form-item>
        <el-form-item label="优惠门槛（元）"><el-input-number v-model="editDraft.promotion_threshold" :min="0" :precision="2" /></el-form-item>
        <el-form-item :label="editDraft.promotion_type === 'percent' ? '减价比例（%）' : '优惠金额（元）'"><el-input-number v-model="editDraft.promotion_value" :min="0" :max="editDraft.promotion_type === 'percent' ? 100 : undefined" :precision="2" /></el-form-item>
        <el-form-item label="优惠封顶（元）"><div class="nullable-number"><el-input-number v-model="editDraft.promotion_max_discount" :min="0" :precision="2" /><el-button v-if="editDraft.promotion_max_discount !== null" text @click="editDraft.promotion_max_discount = null">不封顶</el-button></div></el-form-item>
        <el-form-item label="优惠资格备注" class="span-2"><el-input v-model="editDraft.promotion_note" /></el-form-item>
        <el-form-item class="span-2"><el-checkbox v-model="editDraft.promotion_eligible">已确认当前账号满足优惠使用条件</el-checkbox></el-form-item>
        <div class="span-2 coupon-editor">
          <div class="section-heading compact"><div><h3>额外优惠规则</h3><p>可替换当前商品的额外优惠券列表。</p></div><el-button size="small" @click="addPromotion('edit')">添加优惠券</el-button></div>
          <article v-for="(coupon, index) in editPromotions" :key="index" class="coupon-row">
            <div class="coupon-title"><strong>优惠券 {{ index + 1 }}</strong><el-button text type="danger" @click="removePromotion('edit', index)">删除</el-button></div>
            <div class="form-grid">
              <el-form-item label="名称"><el-input v-model="coupon.name" /></el-form-item>
              <el-form-item label="类型"><el-select v-model="coupon.promotion_type"><el-option label="直接减金额" value="fixed"/><el-option label="满额减" value="threshold"/><el-option label="百分比折扣" value="percent"/></el-select></el-form-item>
              <el-form-item label="门槛（元）"><el-input-number v-model="coupon.threshold" :min="0" :precision="2"/></el-form-item>
              <el-form-item :label="coupon.promotion_type === 'percent' ? '折扣比例（%）' : '优惠金额（元）'"><el-input-number v-model="coupon.value" :min="0" :max="coupon.promotion_type === 'percent' ? 100 : undefined" :precision="2"/></el-form-item>
              <el-form-item label="优惠封顶（元）"><div class="nullable-number"><el-input-number v-model="coupon.max_discount" :min="0" :precision="2"/><el-button v-if="coupon.max_discount !== null" text @click="coupon.max_discount = null">不封顶</el-button></div></el-form-item>
              <el-form-item label="叠加互斥组"><el-input v-model="coupon.exclusive_group" placeholder="同组最多使用一张"/></el-form-item>
              <el-form-item label="门槛口径"><el-select v-model="coupon.threshold_basis"><el-option label="优惠前金额" value="original_subtotal"/><el-option label="前序优惠后金额" value="remaining_subtotal"/></el-select></el-form-item>
              <el-form-item label="优先级"><el-input-number v-model="coupon.priority" :min="1" :max="999" :precision="0"/></el-form-item>
              <el-form-item class="span-2"><el-checkbox v-model="coupon.eligible">已确认有资格使用</el-checkbox><el-checkbox v-model="coupon.stackable">平台明确允许与其他券叠加</el-checkbox></el-form-item>
              <el-form-item class="span-2" label="资格 / 规则说明"><el-input v-model="coupon.note"/></el-form-item>
            </div>
          </article>
        </div>
        <el-form-item label="价格来源"><el-select v-model="editDraft.price_source"><el-option label="用户手动录入" value="user_input" /><el-option label="平台结算页面" value="checkout_page" /><el-option label="预估价格" value="estimated" /></el-select></el-form-item>
        <el-form-item class="span-2"><el-checkbox v-model="editDraft.price_confirmed">已核对当前 SKU 售价与规格</el-checkbox></el-form-item>
      </div></el-form>
      <template #footer><div class="dialog-footer"><el-button @click="editVisible = false">取消</el-button><el-button type="primary" :loading="loading" @click="saveEdit">保存修改</el-button></div></template>
    </el-dialog>
  </div>
  <div v-else class="auth-screen">
    <section class="auth-card">
      <div class="auth-logo">C</div>
      <div class="eyebrow">CARTCOMPARE ACCOUNT</div>
      <h1>{{ authMode === 'login' ? '欢迎回来' : '创建 CartCompare 账号' }}</h1>
      <p class="auth-subtitle">登录后，你的比较清单和历史记录会与其他用户隔离保存。</p>
      <el-form label-position="top" @submit.prevent="submitAuth">
        <el-form-item label="用户名"><el-input v-model="authForm.username" autocomplete="username" placeholder="输入用户名" @keyup.enter="submitAuth" /></el-form-item>
        <el-form-item v-if="authMode === 'register'" label="邮箱（可选）"><el-input v-model="authForm.email" autocomplete="email" placeholder="name@example.com" /></el-form-item>
        <el-form-item label="密码"><el-input v-model="authForm.password" type="password" show-password :autocomplete="authMode === 'login' ? 'current-password' : 'new-password'" placeholder="至少10个字符" @keyup.enter="submitAuth" /></el-form-item>
      </el-form>
      <el-alert v-if="authError" :title="authError" type="error" :closable="false" show-icon />
      <el-button type="primary" size="large" class="auth-submit" :loading="authBusy" @click="submitAuth">{{ authMode === 'login' ? '登录' : '注册并登录' }}</el-button>
      <div class="auth-toggle">{{ authMode === 'login' ? '还没有账号？' : '已经有账号？' }}<el-button text type="primary" @click="authMode = authMode === 'login' ? 'register' : 'login'; authError = ''">{{ authMode === 'login' ? '立即注册' : '返回登录' }}</el-button></div>
      <div class="auth-footnote">原型/开发阶段账号 · 请勿使用常用密码</div>
    </section>
  </div>
</template>
