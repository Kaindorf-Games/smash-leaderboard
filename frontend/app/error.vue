<script setup lang="ts">
import type { NuxtError } from '#app'

const props = defineProps<{ error: NuxtError }>()
const { theme } = useTheme()
useHead({ bodyAttrs: { class: computed(() => `theme--${theme.value}`) } })
const title = computed(() => (props.error.statusCode === 404 ? 'Seite nicht gefunden' : 'Etwas ist schiefgelaufen'))
</script>

<template>
  <NuxtLayout>
    <main class="page">
      <div class="stack gap-24">
        <p class="overline">Fehler {{ error.statusCode }}</p>
        <h1>{{ title }}</h1>
        <p class="big">{{ error.statusMessage || error.message }}</p>
        <div><KgButton icon="home" @click="clearError({ redirect: '/' })">Zur Übersicht</KgButton></div>
      </div>
    </main>
  </NuxtLayout>
</template>
