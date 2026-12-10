<script setup>
import { computed } from 'vue'
import { formatCurrency, formatMonthLabel } from '../utils/formatters'

const props = defineProps({
  monthlySummary: {
    type: Array,
    default: () => [],
  },
  expenseByCategory: {
    type: Array,
    default: () => [],
  },
})

const maxMonthlyValue = computed(() => {
  if (props.monthlySummary.length === 0) return 1
  const maxVal = Math.max(
    ...props.monthlySummary.flatMap((row) => [Number(row.income || 0), Number(row.expense || 0)])
  )
  return maxVal > 0 ? maxVal : 1
})

const maxCategoryValue = computed(() => {
  if (props.expenseByCategory.length === 0) return 1
  const maxVal = Math.max(...props.expenseByCategory.map((item) => Number(item.total || 0)))
  return maxVal > 0 ? maxVal : 1
})

function widthPercent(amount, max) {
  if (!amount || amount <= 0) return '0%'
  return `${Math.max(4, Math.min(100, (amount / max) * 100))}%`
}
</script>

<template>
  <div class="analytics-grid">
    <section class="card" aria-label="Monthly Income vs Expense">
      <div class="card-header">
        <h2 class="card-title">Monthly Summary</h2>
      </div>

      <div v-if="monthlySummary.length === 0" class="state-box">
        Add income or expense entries to view monthly totals.
      </div>

      <div v-else class="monthly-bars">
        <div v-for="row in monthlySummary" :key="row.month" class="monthly-row">
          <div class="monthly-meta">
            <strong>{{ formatMonthLabel(row.month) }}</strong>
            <span class="tabular-nums">
              In: <strong style="color: var(--green-700)">{{ formatCurrency(row.income) }}</strong>
              &middot;
              Out: <strong style="color: var(--red-700)">{{ formatCurrency(row.expense) }}</strong>
              &middot;
              Net: <strong>{{ formatCurrency(row.net) }}</strong>
            </span>
          </div>
          <div class="dual-track">
            <div class="bar-track" :title="`Income: ${formatCurrency(row.income)}`">
              <div
                class="bar-fill-income"
                :style="{ width: widthPercent(row.income, maxMonthlyValue) }"
              />
            </div>
            <div class="bar-track" :title="`Expenses: ${formatCurrency(row.expense)}`">
              <div
                class="bar-fill-expense"
                :style="{ width: widthPercent(row.expense, maxMonthlyValue) }"
              />
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="card" aria-label="Expenses by Category">
      <div class="card-header">
        <h2 class="card-title">Expenses by Category</h2>
      </div>

      <div v-if="expenseByCategory.length === 0" class="state-box">
        No expense transactions recorded yet.
      </div>

      <div v-else class="bar-list">
        <div v-for="item in expenseByCategory" :key="item.category">
          <div class="bar-item-header">
            <span>
              <strong>{{ item.category }}</strong>
              <span style="color: var(--text-muted)"> ({{ item.count }})</span>
            </span>
            <span class="tabular-nums" style="font-weight: 600">
              {{ formatCurrency(item.total) }}
            </span>
          </div>
          <div class="bar-track">
            <div
              class="bar-fill-expense"
              :style="{ width: widthPercent(item.total, maxCategoryValue) }"
            />
          </div>
        </div>
      </div>
    </section>
  </div>
</template>
