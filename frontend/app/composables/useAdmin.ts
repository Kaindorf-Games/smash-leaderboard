export function useAdmin() {
  // Stored as a cookie so server-rendered pages know about the login too.
  const token = useCookie<string | null>('kg_admin', { sameSite: 'strict', maxAge: 60 * 60 * 24 * 7 })
  const isAdmin = computed(() => !!token.value)

  async function login(password: string) {
    await $fetch('/api/auth/login', { method: 'POST', body: { password } })
    token.value = password
  }

  function logout() {
    token.value = null
  }

  return { token, isAdmin, login, logout }
}
