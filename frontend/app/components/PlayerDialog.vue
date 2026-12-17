<script setup lang="ts">
import type { Match, Player, Tournament } from '~/types'

const props = defineProps<{ tournament: Tournament; players: Map<number, Player> }>()
const { state, close } = usePlayerDialog()
const { isAdmin } = useAdmin()

const open = computed({
  get: () => isAdmin.value && state.value?.tournamentId === props.tournament.id && player.value != null,
  set: (v) => {
    if (!v) close()
  },
})
const player = computed(() => (state.value ? props.players.get(state.value.playerId) : undefined))
const standing = computed(() => props.tournament.standings.find((s) => s.player_id === player.value?.id))
const matches = computed(() =>
  player.value ? matchesOf(props.tournament, player.value.id).sort((a, b) => a.round - b.round) : [],
)
const played = computed(() => matches.value.filter((m) => m.status === 'done' && !m.is_bye).length)
const next = computed(() => matches.value.find((m) => m.status !== 'done'))
const lastRound = computed(() => props.tournament.rounds.length)

const statusText = computed(() => {
  const s = standing.value
  if (!props.tournament.rounds.length) return 'Turnierbaum noch nicht erstellt'
  if (!s) return '–'
  if (s.rank == null) return `Noch im Turnier (${roundName(props.tournament, s.round_reached)})`
  if (s.round_reached === lastRound.value) return `${s.rank}. Platz im Finale`
  return `Ausgeschieden im ${roundName(props.tournament, s.round_reached)}`
})

function myPlace(m: Match) {
  return m.entries.find((e) => e.player_id === player.value?.id)?.placement ?? null
}
function others(m: Match) {
  return [...m.entries]
    .filter((e) => e.player_id !== player.value?.id)
    .sort((a, b) => (a.placement ?? a.slot + 10) - (b.placement ?? b.slot + 10))
}
function resultText(m: Match) {
  if (m.is_bye) return 'Freilos – automatisch weiter'
  const p = myPlace(m)
  if (p == null) return m.status === 'ready' ? 'Bereit' : 'Wartet auf Gegner'
  if (m.round === lastRound.value) return `${p}. Platz`
  return p <= props.tournament.advance_per_match ? `${p}. Platz – weiter` : `${p}. Platz – ausgeschieden`
}
</script>

<template>
  <KgDialog v-model="open" :title="player?.gamertag ?? ''" icon="person">
    <template v-if="player">
      <div class="row gap-8 wrap">
        <span v-if="player.real_name" class="chip neutral"><span class="icon">badge</span>{{ player.real_name }}</span>
        <span v-if="player.school_class" class="chip neutral"><span class="icon">school</span>{{ player.school_class }}</span>
        <span v-if="player.seed" class="chip primary"><span class="icon">star</span>Gesetzt #{{ player.seed }}</span>
      </div>

      <div class="tiles">
        <div class="tile">
          <span class="value monospace">{{ standing?.rank ?? '–' }}</span>
          <span class="caption">Platz</span>
        </div>
        <div class="tile">
          <span class="value monospace">{{ played }}</span>
          <span class="caption">Games gespielt</span>
        </div>
        <div class="tile">
          <span class="value monospace">{{ next?.scheduled_at ? formatTime(next.scheduled_at) : next ? gameLabel(next) : '–' }}</span>
          <span class="caption">Nächstes Game</span>
        </div>
      </div>

      <p class="status"><span class="icon">flag</span>{{ statusText }}</p>

      <div v-if="matches.length" class="stack gap-8">
        <h6>Games</h6>
        <div v-for="m in matches" :key="m.id" class="game" :class="{ current: m.id === next?.id }">
          <div class="row between gap-8 wrap">
            <span class="title">
              {{ m.round === lastRound ? 'Finale' : roundName(tournament, m.round) }} · {{ gameLabel(m) }}
              <span v-if="m.scheduled_at" class="muted monospace">· {{ formatTime(m.scheduled_at) }}</span>
            </span>
            <span
              class="chip"
              :class="myPlace(m) == null ? 'neutral' : (myPlace(m)! <= tournament.advance_per_match || m.round === lastRound) ? 'secondary' : 'warning'"
            >{{ resultText(m) }}</span>
          </div>
          <p v-if="others(m).length" class="small">
            gegen
            <template v-for="(e, i) in others(m)" :key="e.player_id">
              <PlayerLink :player="players.get(e.player_id)" /><span v-if="e.placement" class="muted"> ({{ e.placement }}.)</span><span v-if="i < others(m).length - 1">, </span>
            </template>
          </p>
        </div>
      </div>
    </template>
  </KgDialog>
</template>

<style scoped>
.tiles { display: grid; gap: 12px; grid-template-columns: repeat(3, 1fr); }
.tile {
  align-items: center;
  background: var(--surface-sunken);
  border-radius: 12px;
  display: flex;
  flex-direction: column;
  padding: 12px;
}
.value { color: var(--heading); font-size: 1.75rem; font-weight: 600; }
.caption { color: var(--text); font-size: 0.75rem; font-weight: 500; letter-spacing: 0.05em; text-align: center; }
.status { align-items: center; color: var(--heading); display: flex; font-weight: 500; gap: 8px; }
.status .icon { color: var(--secondary); }
.game {
  border: 1px solid var(--line);
  border-radius: 12px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 10px 12px;
}
.game.current { border-color: var(--secondary); }
.title { color: var(--heading); font-weight: 600; }
.small { font-size: 0.875rem; }
.small :deep(.player-link) { color: var(--heading); }
</style>
