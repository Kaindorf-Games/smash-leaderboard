import type { FetchError } from 'ofetch'

type Method = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'

export function useApi() {
  const { token, logout } = useAdmin()
  const toast = useToast()

  async function api<T>(path: string, opts: { method?: Method; body?: unknown } = {}): Promise<T> {
    try {
      return await $fetch<T>(`/api${path}`, {
        method: opts.method ?? 'GET',
        body: opts.body as BodyInit | Record<string, unknown> | undefined,
        headers: token.value ? { 'X-Admin-Token': token.value } : undefined,
      })
    } catch (e) {
      const err = e as FetchError
      if (err.statusCode === 401 && token.value) logout()
      const msg = errorMessage(err)
      toast.show(msg, 'error')
      throw e
    }
  }

  return { api }
}

export function errorMessage(err: FetchError): string {
  const detail = err.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg
  return 'Etwas ist schiefgelaufen. Ist das Backend erreichbar?'
}
