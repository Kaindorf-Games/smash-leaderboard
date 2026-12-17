<script setup lang="ts">
import type { Match, Player } from '~/types'

const props = defineProps<{
  match: Match
  players: Map<number, Player>
  isFinal: boolean
  editable: boolean
  /** Players per match and how many advance */
  size: number
  advance: number
  /** Placeholder per feeder match of a later-round match ("Top 2 aus Game 3") */
  feeders?: string[]
  highlight?: boolean
}>()
const emit = defineEmits<{ edit: [Match] }>()
const hovered = defineModel<number | null>('hovered', { default: null })

type Row = { player_id: number; placement: number | null; swapped_with?: number | null; player?: Player } | { empty: string }

const rows = computed<Row[]>(() => {
  const m = props.match
  if (m.round === 1 || m.status === 'done') {
    const entries = [...m.entries]
    if (m.status === 'done') entries.sort((a, b) => (a.placement ?? 9) - (b.placement ?? 9))
    return entries.map((e) => ({ ...e, player: props.players.get(e.player_id) }))
  }
  // Later rounds: feeder j fills slots j*advance ... (j+1)*advance-1.
  return Array.from({ length: props.size }, (_, slot) => {
    const e = m.entries.find((x) => x.slot === slot)
    if (e) return { ...e, player: props.players.get(e.player_id) }
    return { empty: props.feeders?.[Math.floor(slot / props.advance)] ?? 'offen' }
  })
})

function outcome(placement: number | null) {
  if (placement == null) return ''
  if (props.isFinal) return `place-${Math.min(placement, 4)}`
  return placement <= props.advance ? 'advance' : 'out'
}
</script>

<template>
  <div class="match" :class="[match.status, { bye: match.is_bye, final: isFinal, highlight }]">
    <div class="head row between gap-8">
      <div class="row gap-8">
        <span class="label">{{ isFinal ? 'Finale' : gameLabel(match) }}</span>
        <span v-if="match.scheduled_at" class="time monospace">{{ formatTime(match.scheduled_at) }}</span>
      </div>
      <span v-if="match.is_bye" class="chip neutral">Freilos</span>
      <span v-else-if="match.status === 'ready'" class="chip secondary"><span class="icon">play_arrow</span>Bereit</span>
      <span v-else-if="match.status === 'done'" class="chip primary"><span class="icon">check</span>Fertig</span>
      <span v-else class="chip neutral"><span class="icon">hourglass_top</span>Wartet</span>
    </div>

    <ul>
      <template v-for="(row, i) in rows" :key="'empty' in row ? `e${i}` : row.player_id">
        <li v-if="'empty' in row" class="row gap-8 empty">
          <span class="place" />
          <span class="name ellipsis">{{ row.empty }}</span>
        </li>
        <li
          v-else
          class="row gap-8"
          :class="[outcome(row.placement), { hover: hovered === row.player_id }]"
          @mouseenter="hovered = row.player_id"
          @mouseleave="hovered = null"
        >
          <span class="place monospace">{{ row.placement ?? '' }}</span>
          <span class="name grow"><PlayerLink :player="row.player" /></span>
          <SwapBadge
            v-if="row.swapped_with"
            :partner="players.get(row.swapped_with)"
            @mouseenter="hovered = row.swapped_with ?? null"
            @mouseleave="hovered = row.player_id"
          />
          <span v-if="row.player?.seed" class="seed monospace" title="Gesetzt">#{{ row.player.seed }}</span>
          <span v-if="!isFinal && row.placement != null && row.placement <= advance" class="icon tiny">arrow_forward</span>
        </li>
      </template>
    </ul>

    <button v-if="editable && !match.is_bye && match.status !== 'pending'" class="edit" @click="emit('edit', match)">
      <span class="icon">{{ match.status === 'done' ? 'edit' : 'scoreboard' }}</span>
      {{ match.status === 'done' ? 'Ergebnis ändern' : 'Ergebnis eintragen' }}
    </button>
  </div>
</template>

<style scoped>
.match {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  box-shadow: var(--shadow);
  overflow: hidden;
  position: relative;
  width: 250px;
}
.match.ready {
  background: linear-gradient(color-mix(in srgb, var(--secondary) 15%, transparent), transparent 70%) var(--surface);
  outline: 2px solid var(--secondary);
}
.match.final { width: 270px; outline: 2px solid var(--primary); }
.match.bye { opacity: 0.75; }
.match.highlight { animation: pulse 1s ease-in-out infinite alternate; }
@keyframes pulse { from { outline-color: transparent; } to { outline-color: var(--secondary); } }

.head {
  border-bottom: 1px solid var(--border);
  padding: 8px 12px;
}
.label { color: var(--heading); font-size: 0.875rem; font-weight: 600; }
.time { color: var(--text); font-size: 0.875rem; }

ul { list-style: none; margin: 0; padding: 4px; }
li {
  border-radius: 6px;
  color: var(--heading);
  font-size: 0.9375rem;
  min-height: 34px;
  padding: 4px 8px;
  transition: background 0.15s;
}
.name { min-width: 0; overflow: hidden; }
li.hover { background: var(--primary-soft); }
li.empty .name { color: var(--text); font-size: 0.8125rem; font-style: italic; }
li.out { opacity: 0.45; }
li.advance .place, li.advance .tiny { color: var(--secondary); }
li.advance .name { font-weight: 600; }

.place {
  color: var(--text);
  flex-shrink: 0;
  font-weight: 600;
  text-align: center;
  width: 16px;
}
.seed {
  background: var(--primary-soft);
  border-radius: 6px;
  color: var(--primary);
  font-size: 0.75rem;
  font-weight: 600;
  padding: 0 6px;
}
.tiny { font-size: 16px; }

li.place-1 .place { color: var(--gold); }
li.place-2 .place { color: var(--silver); }
li.place-3 .place { color: var(--bronze); }
li.place-1 .name { font-weight: 600; }

.edit {
  align-items: center;
  background: var(--secondary-soft);
  border: none;
  border-top: 1px solid var(--border);
  color: var(--secondary);
  cursor: pointer;
  display: flex;
  font: inherit;
  font-size: 0.8125rem;
  font-weight: 500;
  gap: 6px;
  justify-content: center;
  letter-spacing: 0.05em;
  padding: 8px;
  transition: 0.2s;
  width: 100%;
}
.edit .icon { font-size: 18px; }
.edit:hover { filter: brightness(1.1); }
.match.done .edit { background: transparent; color: var(--text); }
.match.done .edit:hover { background: var(--surface-hover); }
</style>
