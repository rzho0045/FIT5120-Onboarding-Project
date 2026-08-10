<script setup>
// The header accepts context labels while retaining one product-wide structure.
defineProps({
  title: { type: String, default: 'Sensory Routes' },
  subtitle: { type: String, default: 'Melbourne CBD' },
  homePath: { type: String, default: '/plan' },
  navigationIcon: { type: Boolean, default: false },
})
</script>

<template>
  <header class="app-header">
    <div class="header-content">
      <RouterLink class="brand" :to="homePath" :aria-label="`${title} home`">
        <span class="brand-mark" :class="{ 'navigation-mark': navigationIcon }" aria-hidden="true">
          <svg v-if="navigationIcon" viewBox="0 0 24 24" role="img">
            <path d="M5 18c2-5 4-2 7-7s5-2 7-7" />
            <path d="m15 4 4 0 0 4" />
          </svg>
          <svg v-else viewBox="0 0 24 24" role="img">
            <path d="M12 21s7-5.2 7-12A7 7 0 0 0 5 9c0 6.8 7 12 7 12Z" />
            <circle cx="12" cy="9" r="2.3" />
          </svg>
        </span>
        <span><strong>{{ title }}</strong><small>{{ subtitle }}</small></span>
      </RouterLink>

      <!-- Each page can supply its own context-specific header action. -->
      <slot name="action" />
    </div>
  </header>
</template>

<style scoped>
/* Use a filled marker to distinguish an active navigation session. */
.navigation-mark { color: white; background: var(--green); }
</style>
