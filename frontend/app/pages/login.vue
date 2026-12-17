<script setup lang="ts">
import type { FetchError } from 'ofetch'

const { login } = useAdmin()
const toast = useToast()
const route = useRoute()
const password = ref('')
const loading = ref(false)
const error = ref('')

async function submit() {
  loading.value = true
  error.value = ''
  try {
    await login(password.value)
    toast.show('Als Admin angemeldet')
    await navigateTo(typeof route.query.next === 'string' && route.query.next.startsWith('/') ? route.query.next : '/')
  } catch (e) {
    error.value = (e as FetchError).statusCode === 401 ? 'Falsches Passwort' : 'Backend nicht erreichbar'
  } finally {
    loading.value = false
  }
}

useHead({ title: 'Admin-Login – Kaindorf Games Smash' })
</script>

<template>
  <main class="page centered">
    <KgCard padding="xl" class="login">
      <form class="stack gap-24" @submit.prevent="submit">
        <SectionHeader icon="admin_panel_settings" title="Admin-Login" subtitle="Zum Verwalten von Turnieren und Ergebnissen" />
        <div class="field">
          <label for="pw">Passwort</label>
          <input id="pw" v-model="password" class="input" type="password" autocomplete="current-password" required autofocus>
          <p v-if="error" class="small err">{{ error }}</p>
        </div>
        <KgButton type="submit" icon="login" big :loading="loading">Anmelden</KgButton>
      </form>
    </KgCard>
  </main>
</template>

<style scoped>
.centered { min-height: 100vh; justify-content: center; }
main.page > .login { max-width: 480px; }
.err { color: var(--error); }
</style>
