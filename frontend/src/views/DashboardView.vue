<script setup>
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { deleteTransaction, extractErrorMessage, fetchSummary } from '../api/client'
import MonthlySummaryChart from '../components/MonthlySummaryChart.vue'
import SummaryCards from '../components/SummaryCards.vue'
import TransactionForm from '../components/TransactionForm.vue'
import TransactionTable from '../components/TransactionTable.vue'

const summary = ref({
  total_income: 0,
  total_expense: 0,
  balance: 0,
  transaction_count: 0,
  recent_transactions: [],
  monthly_summary: [],
  expense_by_category: [],
})

const loading = ref(true)
const errorMessage = ref('')
const deletingId = ref('')

async function loadDashboard() {
  loading.value = true
  errorMessage.value = ''
  try {
    summary.value = await fetchSummary(5)
  } catch (error) {
    errorMessage.value = extractErrorMessage(error, 'Failed to load dashboard data.')
  } finally {
    loading.value = false
  }
}

async function handleDelete(txId) {
  deletingId.value = txId
  errorMessage.value = ''
  try {
    await deleteTransaction(txId)
    await loadDashboard()
  } catch (error) {
    errorMessage.value = extractErrorMessage(error, 'Failed to delete transaction.')
  } finally {
    deletingId.value = ''
  }
}

onMounted(loadDashboard)
</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1 class="page-title">Personal Finance Dashboard</h1>
        <p class="page-description">
          Track income, expenses, and monthly spending trends backed by Redis.
        </p>
      </div>
      <button type="button" class="btn btn-secondary" :disabled="loading" @click="loadDashboard">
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

    <div class="dashboard-grid" style="margin-bottom: 1.5rem">
      <TransactionForm @created="loadDashboard" />

      <section class="card" aria-label="Recent Transactions">
        <div class="card-header">
          <h2 class="card-title">Recent Transactions</h2>
          <RouterLink to="/transactions" class="btn btn-secondary">View All</RouterLink>
        </div>

        <TransactionTable
          :transactions="summary.recent_transactions"
          :loading="loading"
          :deleting-id="deletingId"
          empty-message="No transactions yet. Add your first income or expense on the left."
          @delete="handleDelete"
        />
      </section>
    </div>

    <MonthlySummaryChart
      :monthly-summary="summary.monthly_summary"
      :expense-by-category="summary.expense_by_category"
    />
  </div>
</template>
