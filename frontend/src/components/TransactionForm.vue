<script setup>
import { reactive, ref } from 'vue'
import { createTransaction, extractErrorMessage } from '../api/client'
import { SUPPORTED_CATEGORIES, todayIsoDate } from '../utils/formatters'

const emit = defineEmits(['created'])

const form = reactive({
  type: 'expense',
  amount: '',
  category: 'Food',
  description: '',
  date: todayIsoDate(),
})

const fieldErrors = reactive({
  amount: '',
  category: '',
  description: '',
  date: '',
})

const submitting = ref(false)
const apiError = ref('')
const successMessage = ref('')

function setType(nextType) {
  form.type = nextType
  if (nextType === 'income' && form.category === 'Food') {
    form.category = 'Salary'
  } else if (nextType === 'expense' && form.category === 'Salary') {
    form.category = 'Food'
  }
}

function validateForm() {
  fieldErrors.amount = ''
  fieldErrors.category = ''
  fieldErrors.description = ''
  fieldErrors.date = ''

  let valid = true
  const rawAmount = String(form.amount).trim()
  const numericAmount = Number(rawAmount)

  if (!rawAmount || !Number.isFinite(numericAmount) || numericAmount <= 0) {
    fieldErrors.amount = 'Enter a positive amount greater than 0.'
    valid = false
  } else if (numericAmount > 1000000000) {
    fieldErrors.amount = 'Amount cannot exceed 1,000,000,000.'
    valid = false
  } else if (!/^\d+(\.\d{1,2})?$/.test(rawAmount)) {
    fieldErrors.amount = 'Amount can have at most 2 decimal places.'
    valid = false
  }

  if (!SUPPORTED_CATEGORIES.includes(form.category)) {
    fieldErrors.category = 'Please choose a supported category.'
    valid = false
  }

  const trimmedDesc = form.description.trim()
  if (!trimmedDesc) {
    fieldErrors.description = 'Description cannot be empty.'
    valid = false
  } else if (trimmedDesc.length > 200) {
    fieldErrors.description = 'Description must be 200 characters or fewer.'
    valid = false
  }

  if (!/^\d{4}-\d{2}-\d{2}$/.test(form.date)) {
    fieldErrors.date = 'Choose a valid date in YYYY-MM-DD format.'
    valid = false
  }

  return valid
}

async function handleSubmit() {
  apiError.value = ''
  successMessage.value = ''

  if (!validateForm()) {
    return
  }

  submitting.value = true
  try {
    const created = await createTransaction({
      type: form.type,
      amount: Number(Number(form.amount).toFixed(2)),
      category: form.category,
      description: form.description.trim(),
      date: form.date,
    })

    successMessage.value = `Saved ${created.type} (${created.category}) successfully.`
    form.amount = ''
    form.description = ''
    form.date = todayIsoDate()
    emit('created', created)
  } catch (error) {
    apiError.value = extractErrorMessage(error, 'Failed to save transaction.')
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <section class="card" aria-label="Add Transaction">
    <div class="card-header">
      <h2 class="card-title">Add Transaction</h2>
    </div>

    <div v-if="apiError" class="alert alert-error" role="alert">
      {{ apiError }}
    </div>
    <div v-if="successMessage" class="alert alert-success" role="status">
      {{ successMessage }}
    </div>

    <form class="form-stack" novalidate @submit.prevent="handleSubmit">
      <div class="field">
        <label>Transaction Type</label>
        <div class="type-toggle">
          <button
            type="button"
            class="type-btn"
            :class="{ 'active-expense': form.type === 'expense' }"
            @click="setType('expense')"
          >
            Expense
          </button>
          <button
            type="button"
            class="type-btn"
            :class="{ 'active-income': form.type === 'income' }"
            @click="setType('income')"
          >
            Income
          </button>
        </div>
      </div>

      <div class="form-row">
        <div class="field">
          <label for="tx-amount">Amount (INR)</label>
          <input
            id="tx-amount"
            v-model="form.amount"
            class="input tabular-nums"
            type="number"
            step="0.01"
            min="0.01"
            placeholder="0.00"
            required
          />
          <p v-if="fieldErrors.amount" class="field-error">{{ fieldErrors.amount }}</p>
        </div>

        <div class="field">
          <label for="tx-date">Date</label>
          <input id="tx-date" v-model="form.date" class="input" type="date" required />
          <p v-if="fieldErrors.date" class="field-error">{{ fieldErrors.date }}</p>
        </div>
      </div>

      <div class="field">
        <label for="tx-category">Category</label>
        <select id="tx-category" v-model="form.category" class="select">
          <option v-for="cat in SUPPORTED_CATEGORIES" :key="cat" :value="cat">
            {{ cat }}
          </option>
        </select>
        <p v-if="fieldErrors.category" class="field-error">{{ fieldErrors.category }}</p>
      </div>

      <div class="field">
        <label for="tx-description">Description</label>
        <input
          id="tx-description"
          v-model="form.description"
          class="input"
          type="text"
          maxlength="200"
          placeholder="e.g., Campus cafeteria lunch or monthly stipend"
          required
        />
        <p v-if="fieldErrors.description" class="field-error">{{ fieldErrors.description }}</p>
      </div>

      <button type="submit" class="btn btn-primary" :disabled="submitting">
        {{ submitting ? 'Saving...' : form.type === 'income' ? 'Add Income' : 'Add Expense' }}
      </button>
    </form>
  </section>
</template>
