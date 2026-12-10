import axios from 'axios'

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '',
  timeout: 8000,
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
})

export function extractErrorMessage(error, fallback = 'Something went wrong. Please try again.') {
  if (error?.response?.data) {
    const { detail } = error.response.data
    if (typeof detail === 'string' && detail.trim()) {
      return detail
    }
    if (Array.isArray(detail) && detail.length > 0) {
      return detail
        .map((item) => {
          const field = Array.isArray(item.loc) ? item.loc[item.loc.length - 1] : ''
          return field ? `${field}: ${item.msg}` : item.msg
        })
        .join(' | ')
    }
  }
  if (error?.code === 'ECONNABORTED') {
    return 'Request timed out. Please verify the FastAPI backend is running.'
  }
  if (error?.message) {
    return error.message
  }
  return fallback
}

export async function fetchHealth() {
  const { data } = await apiClient.get('/health')
  return data
}

export async function fetchCategories() {
  const { data } = await apiClient.get('/api/categories')
  return data
}

export async function fetchSummary(recentLimit = 5) {
  const { data } = await apiClient.get('/api/summary', {
    params: { recent_limit: recentLimit },
  })
  return data
}

export async function fetchTransactions(filters = {}) {
  const params = {}
  if (filters.type) params.type = filters.type
  if (filters.category) params.category = filters.category
  if (filters.month) params.month = filters.month
  if (filters.limit) params.limit = filters.limit

  const { data } = await apiClient.get('/api/transactions', { params })
  return data
}

export async function createTransaction(payload) {
  const { data } = await apiClient.post('/api/transactions', payload)
  return data
}

export async function deleteTransaction(id) {
  const { data } = await apiClient.delete(`/api/transactions/${encodeURIComponent(id)}`)
  return data
}
