<script setup>
import { formatCurrency } from '../utils/formatters'

defineProps({
  totalIncome: {
    type: Number,
    default: 0,
  },
  totalExpense: {
    type: Number,
    default: 0,
  },
  balance: {
    type: Number,
    default: 0,
  },
  transactionCount: {
    type: Number,
    default: 0,
  },
})
</script>

<template>
  <section class="summary-grid" aria-label="Financial Summary">
    <article class="card metric-card">
      <span class="metric-label">Total Income</span>
      <span class="metric-value income tabular-nums">{{ formatCurrency(totalIncome) }}</span>
      <span class="metric-sub">Recorded inflows across all dates</span>
    </article>

    <article class="card metric-card">
      <span class="metric-label">Total Expenses</span>
      <span class="metric-value expense tabular-nums">{{ formatCurrency(totalExpense) }}</span>
      <span class="metric-sub">Recorded outflows across categories</span>
    </article>

    <article class="card metric-card">
      <span class="metric-label">Current Balance</span>
      <span
        class="metric-value tabular-nums"
        :class="balance >= 0 ? 'balance-positive' : 'balance-negative'"
      >
        {{ formatCurrency(balance) }}
      </span>
      <span class="metric-sub">{{ transactionCount }} total transaction(s)</span>
    </article>
  </section>
</template>
