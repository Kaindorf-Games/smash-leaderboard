<script setup lang="ts">
withDefaults(defineProps<{ padding?: 'xs' | 'sm' | 'md' | 'lg' | 'xl' }>(), { padding: 'md' })
</script>

<template>
  <div class="card" :class="`padding-${padding}`"><slot /></div>
</template>

<style scoped>
.card {
  background-color: var(--surface);
  border: 1px solid var(--border);
  box-shadow: var(--shadow);
}
.padding-xs { border-radius: 8px; padding: 12px; }
.padding-sm { border-radius: 16px; padding: 16px; }
.padding-md { border-radius: 16px; padding: 24px; }
.padding-lg { border-radius: 24px; padding: 32px; }
.padding-xl { border-radius: 32px; padding: 48px; }
@media screen and (max-width: 768px) {
  .padding-xl { border-radius: 24px; padding: 32px; }
  .padding-lg { border-radius: 16px; padding: 24px; }
}
</style>
