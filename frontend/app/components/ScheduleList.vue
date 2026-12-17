<script setup lang="ts">
import type { Match, Player, Tournament } from '~/types'

const props = withDefaults(
  defineProps<{
    tournament: Tournament
    players: Map<number, Player>
    /** Only show games without a result */
    upcomingOnly?: boolean
    limit?: number
    big?: boolean
  }>(),
  { upcomingOnly: false, limit: 0, big: false },
)

const list = computed(() => {
  const all = props.upcomingOnly ? upcomingGames(props.tournament) : games(props.tournament)
  return props.limit ? all.slice(0, props.limit) : all
})
const nextId = computed(() => readyGames(props.tournament)[0]?.id)
const isFinal = (m: Match) => m.round === props.tournament.rounds.length

function sides(m: Match) {
  if (m.round === 1 || m.entries.length === 4) return null
  const [a, b] = feederLabels(props.tournament, m)
  const has = (slots: number[]) => m.entries.some((e) => slots.includes(e.slot))
  return { first: has([0, 1]) ? null : a, second: has([2, 3]) ? null : b }
}

function ordered(m: Match) {
  const e = [...m.entries]
  return m.status === 'done' ? e.sort((x, y) => (x.placement ?? 9) - (y.placement ?? 9)) : e.sort((x, y) => x.slot - y.slot)
}
</script>

<template>
  <ol class="schedule" :class="{ big }">
    <li v-for="m in list" :key="m.id" class="game" :class="[m.status, { next: m.id === nextId }]">
      <div class="when stack">
        <span class="time monospace">{{ m.scheduled_at ? formatTime(m.scheduled_at) : '--:--' }}</span>
        <span class="num">{{ gameLabel(m) }}</span>
      </div>
      <div class="what stack gap-4 grow">
        <div class="row gap-8 wrap">
          <span class="round">{{ isFinal(m) ? 'Finale' : roundName(tournament, m.round) }}</span>
          <span v-if="m.id === nextId" class="chip secondary"><span class="icon">play_arrow</span>Als Nächstes</span>
          <span v-else-if="m.status === 'ready'" class="chip secondary">Bereit</span>
          <span v-else-if="m.status === 'done'" class="chip primary"><span class="icon">check</span>Fertig</span>
          <span v-else class="chip neutral">Wartet</span>
        </div>
        <div class="players row gap-8 wrap">
          <span
            v-for="e in ordered(m)"
            :key="e.player_id"
            class="p"
            :class="{ adv: e.placement != null && e.placement <= 2, out: e.placement != null && e.placement > 2 }"
          >
            <span v-if="e.placement" class="pl monospace">{{ e.placement }}.</span>
            <PlayerLink :player="players.get(e.player_id)" />
          </span>
          <template v-if="sides(m)">
            <span v-if="sides(m)!.first" class="p tbd">{{ sides(m)!.first }}</span>
            <span v-if="sides(m)!.second" class="p tbd">{{ sides(m)!.second }}</span>
          </template>
        </div>
      </div>
    </li>
    <li v-if="!list.length" class="empty">
      {{ upcomingOnly ? 'Alle Games sind gespielt.' : 'Noch keine Games – zuerst den Turnierbaum erstellen.' }}
    </li>
  </ol>
</template>

<style scoped>
.schedule { display: flex; flex-direction: column; gap: 8px; list-style: none; margin: 0; padding: 0; }
.game {
  align-items: center;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  display: flex;
  gap: 16px;
  padding: 12px 16px;
}
.game.next {
  background: linear-gradient(90deg, color-mix(in srgb, var(--secondary) 18%, transparent), transparent 60%) var(--surface);
  outline: 2px solid var(--secondary);
}
.game.done { opacity: 0.6; }
.when { align-items: center; flex-shrink: 0; width: 72px; }
.time { color: var(--heading); font-size: 1.375rem; font-weight: 600; }
.num { color: var(--text); font-size: 0.75rem; font-weight: 500; letter-spacing: 0.05em; }
.round { color: var(--heading); font-weight: 600; }
.p {
  align-items: center;
  background: var(--surface-sunken);
  border-radius: 8px;
  color: var(--heading);
  display: inline-flex;
  gap: 4px;
  max-width: 220px;
  padding: 2px 10px;
}
.p.adv { background: var(--secondary-soft); color: var(--secondary); font-weight: 600; }
.p.out { opacity: 0.6; }
.p.tbd { color: var(--text); font-size: 0.8125rem; font-style: italic; }
.pl { font-weight: 600; }
.empty { border: 2px dashed var(--line); border-radius: 12px; padding: 16px; text-align: center; }

.big .game { padding: 16px 24px; gap: 24px; }
.big .when { width: 100px; }
.big .time { font-size: 2rem; }
.big .num { font-size: 0.875rem; }
.big .round { font-size: 1.25rem; }
.big .p { font-size: 1.125rem; padding: 4px 14px; max-width: 320px; }
</style>
