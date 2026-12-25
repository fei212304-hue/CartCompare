<script setup lang="ts">
import type { PromotionDraft } from '../types'

defineProps<{
  promotions: PromotionDraft[]
  title: string
  hint: string
}>()

const emit = defineEmits<{
  (event: 'add'): void
  (event: 'remove', index: number): void
}>()
</script>

<template>
  <div class="span-2 coupon-editor">
    <div class="section-heading compact">
      <div>
        <h3>{{ title }}</h3>
        <p>{{ hint }}</p>
      </div>
      <el-button size="small" @click="emit('add')">添加优惠券</el-button>
    </div>
    <article v-for="(coupon, index) in promotions" :key="index" class="coupon-row">
      <div class="coupon-title">
        <strong>优惠券 {{ index + 1 }}</strong>
        <el-button text type="danger" @click="emit('remove', index)">删除</el-button>
      </div>
      <div class="form-grid">
        <el-form-item label="名称"><el-input v-model="coupon.name" /></el-form-item>
        <el-form-item label="类型">
          <el-select v-model="coupon.promotion_type">
            <el-option label="直接减金额" value="fixed" />
            <el-option label="满额减" value="threshold" />
            <el-option label="百分比折扣" value="percent" />
          </el-select>
        </el-form-item>
        <el-form-item label="门槛（元）">
          <el-input-number v-model="coupon.threshold" :min="0" :precision="2" />
        </el-form-item>
        <el-form-item :label="coupon.promotion_type === 'percent' ? '折扣比例（%）' : '优惠金额（元）'">
          <el-input-number
            v-model="coupon.value"
            :min="0"
            :max="coupon.promotion_type === 'percent' ? 100 : undefined"
            :precision="2"
          />
        </el-form-item>
        <el-form-item label="优惠封顶（元）">
          <div class="nullable-number">
            <el-input-number v-model="coupon.max_discount" :min="0" :precision="2" />
            <el-button v-if="coupon.max_discount !== null" text @click="coupon.max_discount = null">不封顶</el-button>
          </div>
        </el-form-item>
        <el-form-item label="叠加互斥组">
          <el-input v-model="coupon.exclusive_group" placeholder="同组最多使用一张" />
        </el-form-item>
        <el-form-item label="门槛口径">
          <el-select v-model="coupon.threshold_basis">
            <el-option label="优惠前金额" value="original_subtotal" />
            <el-option label="前序优惠后金额" value="remaining_subtotal" />
          </el-select>
        </el-form-item>
        <el-form-item label="优先级">
          <el-input-number v-model="coupon.priority" :min="1" :max="999" :precision="0" />
        </el-form-item>
        <el-form-item class="span-2">
          <el-checkbox v-model="coupon.eligible">已确认有资格使用</el-checkbox>
          <el-checkbox v-model="coupon.stackable">平台明确允许与其他券叠加</el-checkbox>
        </el-form-item>
        <el-form-item class="span-2" label="资格 / 规则说明">
          <el-input v-model="coupon.note" placeholder="例如：新用户券、限指定商品" />
        </el-form-item>
      </div>
    </article>
  </div>
</template>
