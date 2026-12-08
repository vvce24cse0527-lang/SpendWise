<script setup>
import { formatCurrency, formatDate } from '../utils/formatters'

defineProps({
  transactions: {
    type: Array,
    default: () => [],
  },
  loading: {
    type: Boolean,
    default: false,
  },
  deletingId: {
    type: String,
    default: '',
  },
  emptyMessage: {
    type: String,
    default: 'No transactions recorded yet.',
  },
})

defineEmits(['delete'])
</script>

<template>
  <div v-if="loading" class="state-box">Loading transactions...</div>

  <div v-else-if="transactions.length === 0" class="state-box">
    {{ emptyMessage }}
  </div>

  <div v-else class="table-wrap">
    <table class="tx-table">
      <thead>
        <tr>
          <th>Date</th>
          <th>Description</th>
          <th>Category</th>
          <th>Type</th>
          <th class="tx-amount-col">Amount</th>
          <th>Action</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="tx in transactions" :key="tx.id">
          <td class="tabular-nums">{{ formatDate(tx.date) }}</td>
          <td>{{ tx.description }}</td>
          <td>
            <span class="badge badge-category">{{ tx.category }}</span>
          </td>
          <td>
            <span class="badge" :class="tx.type === 'income' ? 'badge-income' : 'badge-expense'">
              {{ tx.type === 'income' ? 'Income' : 'Expense' }}
            </span>
          </td>
          <td
            class="tx-amount-col tabular-nums"
            :style="{ color: tx.type === 'income' ? 'var(--green-700)' : 'var(--red-700)' }"
          >
            {{ tx.type === 'income' ? '+' : '-' }}{{ formatCurrency(tx.amount) }}
          </td>
          <td>
            <button
              type="button"
              class="btn btn-danger-ghost"
              :disabled="deletingId === tx.id"
              @click="$emit('delete', tx.id)"
            >
              {{ deletingId === tx.id ? 'Deleting...' : 'Delete' }}
            </button>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
