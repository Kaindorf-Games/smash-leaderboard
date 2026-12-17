/** Fullscreen spectator mode: hides the sidebar and all admin controls. */
export function usePresentation() {
  return useState<boolean>('presentation', () => false)
}
