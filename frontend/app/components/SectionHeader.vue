<script setup lang="ts">
defineProps<{ icon: string; title: string; subtitle?: string }>()
</script>

<template>
  <div class="row gap-16 header">
    <div class="header-icon"><span class="icon">{{ icon }}</span></div>
    <div class="stack grow">
      <h4>{{ title }}</h4>
      <p v-if="subtitle" class="small">{{ subtitle }}</p>
    </div>
    <slot />
  </div>
</template>

<style scoped>
.header { flex-wrap: wrap; }
.header-icon {
  align-items: center;
  background-color: var(--secondary-soft);
  border-radius: 32px;
  color: var(--secondary);
  display: flex;
  flex-shrink: 0;
  height: 48px;
  justify-content: center;
  width: 48px;
}
</style>
