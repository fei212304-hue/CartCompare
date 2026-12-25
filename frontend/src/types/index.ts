export type Platform = 'taobao' | 'tmall' | 'jd' | 'pdd' | 'manual'
export type Unit = 'g' | 'kg' | 'ml' | 'L' | 'piece'
export type PromotionType = 'none' | 'fixed' | 'threshold' | 'percent'
export type FreeShippingBasis = 'before_discount' | 'after_discount'
export type PriceSource = 'user_input' | 'checkout_page' | 'estimated' | 'official_api'

export interface PromotionDraft {
  name: string
  promotion_type: Exclude<PromotionType, 'none'>
  threshold: number
  value: number
  max_discount: number | null
  eligible: boolean
  stackable: boolean
  exclusive_group: string
  threshold_basis: 'original_subtotal' | 'remaining_subtotal'
  priority: number
  note: string
}

export interface ComparisonPromotion extends Omit<PromotionDraft, 'threshold' | 'value' | 'max_discount'> {
  id: number
  threshold: string
  value: string
  max_discount: string | null
}

export interface AddOnCandidateDraft {
  name: string
  unit_price: number
  max_quantity: number
  utility_score: number
}

export interface CartOptimizationPlan {
  additional_spend: string
  discount_unlocked: string
  incremental_net_cost: string
  estimated_order_total: string
  amount_over_threshold: string
  utility_score: number
  total_units: number
  items: Array<{ name: string; quantity: number; unit_price: string; line_total: string }>
}

export interface CartOptimizationResponse {
  session_id: string
  item_id: number
  product_title: string
  base_subtotal: string
  threshold: string
  threshold_discount: string
  currency: string
  status: 'already_qualified' | 'no_feasible_plan' | 'plans_found'
  gap: string
  budget?: string
  plans: CartOptimizationPlan[]
  recommended_plan?: CartOptimizationPlan
  message: string
}

export interface ParseResult {
  status: 'parsed' | 'needs_resolution' | 'needs_confirmation' | 'invalid' | 'unsupported'
  platform: Platform | null
  product_id: string | null
  sku_id: string | null
  canonical_url: string | null
  message: string
  title_hint: string | null
  price_hint: string | null
}

export interface ComparisonItem {
  id: number
  product_title: string
  platform: Platform
  product_id: string
  sku_id: string
  spec_text: string
  unit_price: string
  purchase_quantity: number
  shipping_fee: string
  free_shipping_threshold: string | null
  free_shipping_basis: FreeShippingBasis
  other_fees: string
  promotion_type: PromotionType
  promotion_threshold: string
  promotion_value: string
  promotion_max_discount: string | null
  promotion_note: string
  promotion_eligible: boolean
  price_source: PriceSource
  price_confirmed: boolean
  package_amount_snapshot: string
  package_unit_snapshot: Unit
  units_per_package_snapshot: string
  promotions: ComparisonPromotion[]
  created_at: string
}

export interface ComparisonSession {
  id: string
  name: string
  created_at: string
  updated_at: string
  calculated_at: string | null
  items: ComparisonItem[]
}

export interface CalculationResult {
  item_id: number
  product_title: string
  platform: Platform
  product_id: string
  sku_id: string
  currency: string
  subtotal: string
  discount: string
  shipping: string
  other_fees: string
  total: string
  quantity_total: string
  quantity_unit: string
  unit_cost: string
  unit_label: string
  promotion_applied: boolean
  promotion_eligible: boolean
  promotion_status: string
  applied_promotions: Array<{ id: number | null; name: string; type: string; discount: string; note: string }>
  ineligible_promotions: string[]
  free_shipping_basis: FreeShippingBasis
  price_source: PriceSource
  price_confirmed: boolean
  payment_rank: number
}

export interface CalculationResponse {
  session_id: string
  name: string
  currency: string
  ranking_policy: string
  lowest_payment_item_id: number
  lowest_unit_cost_item_id: number
  results: CalculationResult[]
  disclaimer: string
}

export interface ProductDraft {
  url: string
  platform: Platform
  external_product_id: string
  title: string
  sku_id: string
  spec_text: string
  package_amount: number
  package_unit: Unit
  units_per_package: number
  unit_price: number
  purchase_quantity: number
  shipping_fee: number
  free_shipping_threshold: number | null
  free_shipping_basis: FreeShippingBasis
  other_fees: number
  promotion_type: PromotionType
  promotion_threshold: number
  promotion_value: number
  promotion_max_discount: number | null
  promotion_note: string
  promotion_eligible: boolean
  price_source: Exclude<PriceSource, 'official_api'>
  price_confirmed: boolean
}
