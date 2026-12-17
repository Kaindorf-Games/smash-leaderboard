import type { LiveEvent, LiveStatus } from '~/plugins/live.client'

/** Run `handler` for every live change while the calling component is mounted. */
export function useLive(handler: (e: LiveEvent) => void) {
  let off: (() => void) | undefined
  onMounted(() => {
    off = useNuxtApp().$live.on(handler)
  })
  onBeforeUnmount(() => off?.())
}

export function useLiveStatus() {
  return useState<LiveStatus>('live-status', () => 'connecting')
}
