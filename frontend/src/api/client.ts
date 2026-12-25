import type {
  CalculationResponse,
  ComparisonSession,
  ParseResult,
  ProductDraft,
  PromotionDraft,
  CartOptimizationResponse,
  AddOnCandidateDraft,
} from '../types'

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api'
const TOKEN_KEY = 'cartcompare_token'

export interface AuthResponse {
  token: string
  user: { id: number; username: string; email: string }
}

export interface CurrentUser {
  id: number
  username: string
  email: string
}

export class ApiError extends Error {
  status: number
  payload: unknown

  constructor(message: string, status: number, payload: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.payload = payload
  }
}

function extractError(data: unknown): string | null {
  if (!data) return null
  if (typeof data === 'string') return data.slice(0, 300)
  if (typeof data === 'object') {
    const record = data as Record<string, unknown>
    if (typeof record.detail === 'string') return record.detail
    const first = Object.values(record)[0]
    if (typeof first === 'string') return first
    if (Array.isArray(first)) return first.map(String).join('；')
  }
  return null
}

async function request<T>(path: string, init: RequestInit = {}, authenticated = true): Promise<T> {
  const token = localStorage.getItem(TOKEN_KEY)
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(init.headers as Record<string, string> | undefined || {}),
  }
  if (authenticated && token) headers.Authorization = `Token ${token}`
  const response = await fetch(`${API_BASE}${path}`, { ...init, headers })
  const text = await response.text()
  let data: unknown = null
  if (text) {
    try { data = JSON.parse(text) } catch { data = text }
  }
  if (!response.ok) {
    if (response.status === 401 && authenticated) {
      localStorage.removeItem(TOKEN_KEY)
      window.dispatchEvent(new Event('cartcompare-auth-expired'))
    }
    throw new ApiError(extractError(data) || `请求失败（HTTP ${response.status}）`, response.status, data)
  }
  return data as T
}

export const api = {
  getToken() { return localStorage.getItem(TOKEN_KEY) },
  setToken(token: string) { localStorage.setItem(TOKEN_KEY, token) },
  clearToken() { localStorage.removeItem(TOKEN_KEY) },
  register(username: string, email: string, password: string) {
    return request<AuthResponse>('/auth/register/', {
      method: 'POST', body: JSON.stringify({ username, email, password }),
    }, false)
  },
  login(username: string, password: string) {
    return request<AuthResponse>('/auth/login/', {
      method: 'POST', body: JSON.stringify({ username, password }),
    }, false)
  },
  me() { return request<CurrentUser>('/auth/me/') },
  async logout() {
    try { await request<void>('/auth/logout/', { method: 'POST' }) }
    finally { localStorage.removeItem(TOKEN_KEY) }
  },
  parseLink(url: string, shareText = '') {
    return request<ParseResult>('/links/parse/', {
      method: 'POST', body: JSON.stringify({ url, share_text: shareText }),
    })
  },
  createSession(name: string) {
    return request<{ id: string; name: string; created_at: string; updated_at: string }>('/comparisons/', {
      method: 'POST', body: JSON.stringify({ name }),
    })
  },
  getSession(id: string) { return request<ComparisonSession>(`/comparisons/${id}/`) },
  renameSession(id: string, name: string) {
    return request<{ name: string }>(`/comparisons/${id}/`, { method: 'PATCH', body: JSON.stringify({ name }) })
  },
  deleteSession(id: string) { return request<void>(`/comparisons/${id}/`, { method: 'DELETE' }) },
  getHistory() { return request<ComparisonSession[]>('/comparisons/history/') },
  getProviderStatus() { return request<Record<string, unknown>>('/providers/status/') },
  lookupTaobaoItem(url: string) {
    return request<{ platform: string; product_id: string; data_source: string; fetched_at: string; price_confirmed: boolean; message: string; data: unknown }>('/providers/taobao/item-lookup/', {
      method: 'POST', body: JSON.stringify({ url }),
    })
  },
  addItem(sessionId: string, draft: ProductDraft, promotions: PromotionDraft[] = []) {
    const payload = {
      product: {
        platform: draft.platform,
        external_product_id: draft.external_product_id,
        title: draft.title,
        source_url: draft.url,
        parse_status: draft.platform === 'manual' ? 'manual' : 'parsed',
        data_source: draft.platform === 'manual' ? 'manual' : 'url_parser',
        confirmed: true,
      },
      variant: {
        sku_id: draft.sku_id,
        spec_text: draft.spec_text,
        package_amount: String(draft.package_amount),
        package_unit: draft.package_unit,
        units_per_package: String(draft.units_per_package),
      },
      unit_price: String(draft.unit_price),
      purchase_quantity: draft.purchase_quantity,
      shipping_fee: String(draft.shipping_fee),
      free_shipping_threshold: draft.free_shipping_threshold === null ? null : String(draft.free_shipping_threshold),
      free_shipping_basis: draft.free_shipping_basis,
      other_fees: String(draft.other_fees),
      promotion_type: draft.promotion_type,
      promotion_threshold: String(draft.promotion_threshold),
      promotion_value: String(draft.promotion_value),
      promotion_max_discount: draft.promotion_max_discount === null ? null : String(draft.promotion_max_discount),
      promotion_note: draft.promotion_note,
      promotion_eligible: draft.promotion_eligible,
      price_source: draft.price_source,
      price_confirmed: draft.price_confirmed,
      promotions: promotions.map((promotion) => ({
        ...promotion,
        threshold: String(promotion.threshold),
        value: String(promotion.value),
        max_discount: promotion.max_discount === null ? null : String(promotion.max_discount),
      })),
    }
    return request(`/comparisons/${sessionId}/items/`, { method: 'POST', body: JSON.stringify(payload) })
  },
  updateItem(id: number, payload: Record<string, unknown>) {
    return request(`/comparison-items/${id}/`, { method: 'PATCH', body: JSON.stringify(payload) })
  },
  replacePromotions(id: number, promotions: PromotionDraft[]) {
    return request(`/comparison-items/${id}/promotions/`, {
      method: 'PUT',
      body: JSON.stringify({ promotions: promotions.map((promotion) => ({
        ...promotion,
        threshold: String(promotion.threshold),
        value: String(promotion.value),
        max_discount: promotion.max_discount === null ? null : String(promotion.max_discount),
      })) }),
    })
  },
  optimizeCart(sessionId: string, payload: {
    item_id: number; base_subtotal: string; threshold: string; threshold_discount: string;
    promotion_eligible: boolean; max_additional_spend: string; candidates: AddOnCandidateDraft[];
  }) {
    return request<CartOptimizationResponse>(`/comparisons/${sessionId}/cart-optimization/`, {
      method: 'POST', body: JSON.stringify(payload),
    })
  },
  deleteItem(id: number) { return request<void>(`/comparison-items/${id}/`, { method: 'DELETE' }) },
  calculate(sessionId: string) {
    return request<CalculationResponse>(`/comparisons/${sessionId}/calculate/`, { method: 'POST' })
  },
}
