import type { InjectionKey } from 'vue'

export const TOURNAMENT_ID: InjectionKey<number> = Symbol('tournament-id')

/**
 * Which player's info dialog is open. Keyed by tournament, because the
 * overview page can show games from several tournaments at once.
 */
export function usePlayerDialog() {
  const state = useState<{ tournamentId: number; playerId: number } | null>('player-dialog', () => null)
  return {
    state,
    open: (tournamentId: number, playerId: number) => {
      state.value = { tournamentId, playerId }
    },
    close: () => {
      state.value = null
    },
  }
}
