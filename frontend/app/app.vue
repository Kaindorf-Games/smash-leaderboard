<script setup lang="ts">
const { theme } = useTheme()
useHead({ bodyAttrs: { class: computed(() => `theme--${theme.value}`) } })
</script>

<template>
  <NuxtLayout>
    <NuxtPage />
  </NuxtLayout>
  <ToastHost />
</template>
