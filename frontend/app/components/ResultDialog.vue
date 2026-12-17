<script setup lang="ts">
import type { Match, Player } from '~/types'

const open = defineModel<boolean>({ required: true })
const props = defineProps<{
  match: Match | null
  title: string
  players: Map<number, Player>
  isFinal: boolean
  /** How many of the match advance (top N) */
  advance: number
  busy: boolean
}>()
const emit = defineEmits<{ save: [number[]]; reset: [] }>()

// ranking[i] = player id that finished in place i+1
const ranking = ref<number[]>([])

watch(
  () => [open.value, props.match] as const,
  ([isOpen, m]) => {
    if (!isOpen || !m) return
    ranking.value =
      m.status === 'done'
        ? [...m.entries].sort((a, b) => (a.placement ?? 9) - (b.placement ?? 9)).map((e) => e.player_id)
        : []
  },
  { immediate: true },
)

const entries = computed(() => props.match?.entries ?? [])
const complete = computed(() => entries.value.length > 0 && ranking.value.length === entries.value.length)

function toggle(pid: number) {
  const idx = ranking.value.indexOf(pid)
  if (idx >= 0) {
    // Un-ranking a player also clears everybody ranked after them.
    ranking.value = ranking.value.slice(0, idx)
    return
  }
  ranking.value = [...ranking.value, pid]
  // Last remaining player gets the last place automatically.
  const left = entries.value.filter((e) => !ranking.value.includes(e.player_id))
  if (left.length === 1) ranking.value = [...ranking.value, left[0]!.player_id]
}

function placeOf(pid: number) {
  const i = ranking.value.indexOf(pid)
  return i >= 0 ? i + 1 : null
}

function hint(place: number | null) {
  if (place == null) return ''
  if (props.isFinal) return ['🥇 Sieger', '🥈 2. Platz', '🥉 3. Platz'][place - 1] ?? `${place}. Platz`
  return place <= props.advance ? 'kommt weiter' : 'scheidet aus'
}
</script>

<template>
  <KgDialog v-model="open" :title="title" icon="scoreboard">
    <p>Klicke die Spieler in der Reihenfolge ihrer Platzierung an (1. Platz zuerst).</p>

    <div class="stack gap-8">
      <button
        v-for="e in entries"
        :key="e.player_id"
        class="pick row gap-12"
        :class="{ ranked: placeOf(e.player_id) != null, top: (placeOf(e.player_id) ?? 99) <= advance, final: isFinal }"
        @click="toggle(e.player_id)"
      >
        <span class="badge monospace">{{ placeOf(e.player_id) ?? '' }}</span>
        <span class="stack grow">
          <span class="tag">{{ players.get(e.player_id)?.gamertag }}</span>
          <span class="small muted">
            {{ [players.get(e.player_id)?.real_name, players.get(e.player_id)?.school_class].filter(Boolean).join(' · ') }}
          </span>
        </span>
        <span class="small hint">{{ hint(placeOf(e.player_id)) }}</span>
      </button>
    </div>

    <div class="row gap-8 wrap between">
      <div class="row gap-8">
        <KgButton variant="outlined" icon="restart_alt" :disabled="!ranking.length" @click="ranking = []">Neu</KgButton>
        <KgButton v-if="match?.status === 'done'" variant="opaque" color="error" icon="undo" :loading="busy" @click="emit('reset')">
          Ergebnis löschen
        </KgButton>
      </div>
      <KgButton icon="check" :disabled="!complete" :loading="busy" @click="emit('save', ranking)">Speichern</KgButton>
    </div>
  </KgDialog>
</template>

<style scoped>
.pick {
  background: var(--surface-sunken);
  border: 2px solid var(--line);
  border-radius: 12px;
  color: inherit;
  cursor: pointer;
  font: inherit;
  padding: 10px 14px;
  text-align: left;
  transition: 0.2s;
  width: 100%;
}
.pick:hover { border-color: var(--primary); }
.badge {
  align-items: center;
  border: 2px dashed var(--line);
  border-radius: 50%;
  color: #fff;
  display: flex;
  flex-shrink: 0;
  font-weight: 600;
  height: 36px;
  justify-content: center;
  width: 36px;
}
.tag { color: var(--heading); font-weight: 600; }
.small { font-size: 0.8125rem; }
.ranked .badge { background: var(--text); border: none; }
.ranked.top .badge { background: var(--secondary); }
.ranked.top { border-color: var(--secondary); }
.ranked.top .hint { color: var(--secondary); font-weight: 500; }
.ranked.final .badge { background: var(--primary); }
.ranked.final { border-color: var(--primary); }
.ranked.final .hint { color: var(--primary); }
</style>
