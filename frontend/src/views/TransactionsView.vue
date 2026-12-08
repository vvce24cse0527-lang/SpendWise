<script setup>
import { onMounted, ref, watch } from 'vue'
import { deleteTransaction, extractErrorMessage, fetchTransactions } from '../api/client'
import TransactionFilters from '../components/TransactionFilters.vue'
import TransactionForm from '../components/TransactionForm.vue'
import TransactionTable from '../components/TransactionTable.vue'

const filters = ref({
  type: '',
  category: '',
  month: '',
})

const transactions = ref([])
const count = ref(0)
const loading = ref(true)
const errorMessage = ref('')
const deletingId = ref('')

async function loadTransactions() {
  loading.value = true
  errorMessage.value = ''
  try {
    const data = await fetchTransactions(filters.value)
    transactions.value = data.items
    count.value = data.count
  } catch (error) {
    errorMessage.value = extractErrorMessage(error, 'Failed to fetch transactions.')
  } finally {
    loading.value = false
  }
}

function resetFilters() {
  filters.value = { type: '', category: '', month: '' }
}

async function handleDelete(txId) {
  deletingId.value = txId
  errorMessage.value = ''
  try {
    await deleteTransaction(txId)
    await loadTransactions()
  } catch (error) {
    errorMessage.value = extractErrorMessage(error, 'Failed to delete transaction.')
  } finally {
    deletingId.value = ''
  }
}

watch(filters, loadTransactions, { deep: true })
onMounted(loadTransactions)
</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1 class="page-title">All Transactions</h1>
        <p class="page-description">
          Filter by type, category, or month and manage every recorded entry.
        </p>
      </div>
      <span class="badge badge-category">{{ count }} matching record(s)</span>
    </header>

    <div v-if="errorMessage" class="alert alert-error" role="alert">
      {{ errorMessage }}
    </div>

    <div class="dashboard-grid">
      <TransactionForm @created="loadTransactions" />

      <section class="card" aria-label="Filtered Transaction List">
        <div class="card-header">
          <h2 class="card-title">Transaction History</h2>
        </div>

        <TransactionFilters v-model="filters" @reset="resetFilters" />

        <TransactionTable
          :transactions="transactions"
          :loading="loading"
          :deleting-id="deletingId"
          empty-message="No transactions match the selected filters."
          @delete="handleDelete"
        />
      </section>
    </div>
  </div>
</template>
