<script setup>
import { onMounted, ref } from 'vue'
import { extractErrorMessage, fetchSummary } from '../api/client'
import MonthlySummaryChart from '../components/MonthlySummaryChart.vue'
import SummaryCards from '../components/SummaryCards.vue'
import { formatCurrency, formatMonthLabel } from '../utils/formatters'

const summary = ref({
  total_income: 0,
  total_expense: 0,
  balance: 0,
  transaction_count: 0,
  monthly_summary: [],
  expense_by_category: [],
})

const loading = ref(true)
const errorMessage = ref('')

async function loadAnalytics() {
  loading.value = true
  errorMessage.value = ''
  try {
    summary.value = await fetchSummary(5)
  } catch (error) {
    errorMessage.value = extractErrorMessage(error, 'Failed to load monthly summary.')
  } finally {
    loading.value = false
  }
}

onMounted(loadAnalytics)
</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1 class="page-title">Monthly &amp; Category Summary</h1>
        <p class="page-description">
          Review month-by-month cash flow and top spending categories.
        </p>
      </div>
      <button type="button" class="btn btn-secondary" :disabled="loading" @click="loadAnalytics">
        {{ loading ? 'Refreshing...' : 'Refresh' }}
      </button>
    </header>

    <div v-if="errorMessage" class="alert alert-error" role="alert">
      {{ errorMessage }}
    </div>

    <SummaryCards
      :total-income="summary.total_income"
      :total-expense="summary.total_expense"
      :balance="summary.balance"
      :transaction-count="summary.transaction_count"
    />

    <div v-if="loading" class="card state-box">Loading summary charts...</div>

    <template v-else>
      <MonthlySummaryChart
        :monthly-summary="summary.monthly_summary"
        :expense-by-category="summary.expense_by_category"
        style="margin-bottom: 1.5rem"
      />

      <section class="card" aria-label="Monthly Totals Table">
        <div class="card-header">
          <h2 class="card-title">Monthly Breakdown Table</h2>
        </div>

        <div v-if="summary.monthly_summary.length === 0" class="state-box">
          No monthly data available yet.
        </div>

        <div v-else class="table-wrap">
          <table class="tx-table">
            <thead>
              <tr>
                <th>Month</th>
                <th class="tx-amount-col">Income</th>
                <th class="tx-amount-col">Expenses</th>
                <th class="tx-amount-col">Net Savings</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in summary.monthly_summary" :key="row.month">
                <td>
                  <strong>{{ formatMonthLabel(row.month) }}</strong>
                </td>
                <td class="tx-amount-col tabular-nums" style="color: var(--green-700)">
                  {{ formatCurrency(row.income) }}
                </td>
                <td class="tx-amount-col tabular-nums" style="color: var(--red-700)">
                  {{ formatCurrency(row.expense) }}
                </td>
                <td
                  class="tx-amount-col tabular-nums"
                  :style="{ color: row.net >= 0 ? 'var(--green-900)' : 'var(--red-700)' }"
                >
                  {{ formatCurrency(row.net) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template>
  </div>
</template>
