<script setup>
import { SUPPORTED_CATEGORIES } from '../utils/formatters'

const props = defineProps({
  modelValue: {
    type: Object,
    required: true,
  },
})

const emit = defineEmits(['update:modelValue', 'reset'])

function updateField(field, value) {
  emit('update:modelValue', {
    ...props.modelValue,
    [field]: value,
  })
}
</script>

<template>
  <div class="filter-bar">
    <div class="field">
      <label for="filter-type">Type</label>
      <select
        id="filter-type"
        class="select"
        :value="modelValue.type"
        @change="updateField('type', $event.target.value)"
      >
        <option value="">All Types</option>
        <option value="income">Income</option>
        <option value="expense">Expense</option>
      </select>
    </div>

    <div class="field">
      <label for="filter-category">Category</label>
      <select
        id="filter-category"
        class="select"
        :value="modelValue.category"
        @change="updateField('category', $event.target.value)"
      >
        <option value="">All Categories</option>
        <option v-for="cat in SUPPORTED_CATEGORIES" :key="cat" :value="cat">
          {{ cat }}
        </option>
      </select>
    </div>

    <div class="field">
      <label for="filter-month">Month</label>
      <input
        id="filter-month"
        class="input"
        type="month"
        :value="modelValue.month"
        @input="updateField('month', $event.target.value)"
      />
    </div>

    <button type="button" class="btn btn-secondary" @click="$emit('reset')">
      Clear Filters
    </button>
  </div>
</template>
