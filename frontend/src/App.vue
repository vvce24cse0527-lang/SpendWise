<script setup>
import { onMounted, ref } from 'vue'
import { RouterLink, RouterView } from 'vue-router'
import { fetchHealth } from './api/client'

const mobileNavOpen = ref(false)
const apiHealthy = ref(false)
const healthLabel = ref('Checking API...')

async function checkApiHealth() {
  try {
    const res = await fetchHealth()
    apiHealthy.value = res.status === 'healthy' && res.redis === 'connected'
    healthLabel.value = apiHealthy.value ? 'API & Redis Online' : 'Redis Disconnected'
  } catch {
    apiHealthy.value = false
    healthLabel.value = 'API Unreachable'
  }
}

function closeMobileNav() {
  mobileNavOpen.value = false
}

onMounted(checkApiHealth)
</script>

<template>
  <div class="app-shell">
    <header class="mobile-header">
      <div style="display: flex; align-items: center; gap: 0.6rem">
        <div class="brand-mark" style="width: 32px; height: 32px; font-size: 0.9rem">SW</div>
        <strong style="color: var(--green-900)">SpendWise</strong>
      </div>
      <button
        type="button"
        class="menu-toggle"
        :aria-expanded="mobileNavOpen"
        @click="mobileNavOpen = !mobileNavOpen"
      >
        {{ mobileNavOpen ? 'Close' : 'Menu' }}
      </button>
    </header>

    <aside class="sidebar" :class="{ 'mobile-open': mobileNavOpen }" aria-label="Primary Navigation">
      <div class="brand">
        <div class="brand-mark">SW</div>
        <div>
          <p class="brand-title">SpendWise</p>
          <p class="brand-subtitle">Personal Expense Tracker</p>
        </div>
      </div>

      <nav class="nav-list">
        <RouterLink to="/" class="nav-link" @click="closeMobileNav">Dashboard</RouterLink>
        <RouterLink to="/transactions" class="nav-link" @click="closeMobileNav">
          Transactions
        </RouterLink>
        <RouterLink to="/analytics" class="nav-link" @click="closeMobileNav">
          Monthly Summary
        </RouterLink>
      </nav>

      <div class="sidebar-footer">
        <div class="status-pill" :class="apiHealthy ? 'healthy' : 'degraded'">
          <span class="status-dot" />
          <span>{{ healthLabel }}</span>
        </div>
        <p style="margin: 0.65rem 0 0; font-size: 0.76rem; color: var(--text-muted)">
          Single-workspace demo &middot; FastAPI + Redis
        </p>
      </div>
    </aside>

    <main class="main-area">
      <div class="page-content">
        <RouterView />
      </div>
    </main>
  </div>
</template>
