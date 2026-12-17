export type ToastKind = 'success' | 'error' | 'warning'

interface Toast {
  id: number
  text: string
  kind: ToastKind
}

let nextId = 1

export function useToast() {
  const toasts = useState<Toast[]>('toasts', () => [])

  function show(text: string, kind: ToastKind = 'success') {
    const id = nextId++
    toasts.value = [...toasts.value, { id, text, kind }]
    setTimeout(() => {
      toasts.value = toasts.value.filter((t) => t.id !== id)
    }, 4000)
  }

  return { toasts, show }
}
