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
    /** Admin: allow moving single games */
    editable?: boolean
  }>(),
  { upcomingOnly: false, limit: 0, big: false, editable: false },
)
const emit = defineEmits<{ update: [Tournament] }>()
const { api } = useApi()
const toast = useToast()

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

// Gap to the previous game when it is longer than the normal interval (a break).
function breakBefore(index: number): number {
  const m = list.value[index]
  const prev = list.value[index - 1]
  if (!m?.scheduled_at || !prev?.scheduled_at) return 0
  const gap = (new Date(m.scheduled_at).getTime() - new Date(prev.scheduled_at).getTime()) / 60_000
  return Math.round(gap - props.tournament.match_interval)
}

// --- moving a single game (admin) ---
const editingId = ref<number | null>(null)
const editTime = ref('')
const saving = ref(false)

function startEdit(m: Match) {
  editingId.value = m.id
  editTime.value = m.scheduled_at ? toLocalInput(m.scheduled_at).slice(11, 16) : ''
}

async function saveTime(m: Match, automatic = false) {
  let scheduled_at: string | null = null
  if (!automatic) {
    if (!/^\d{2}:\d{2}$/.test(editTime.value)) return
    // Keep the game's day (or the tournament day); only the clock time changes.
    const base = m.scheduled_at ?? props.tournament.start_time ?? new Date().toISOString()
    scheduled_at = fromLocalInput(`${toLocalInput(base).slice(0, 10)}T${editTime.value}`)
  }
  saving.value = true
  try {
    const t = await api<Tournament>(`/tournaments/${props.tournament.id}/matches/${m.id}/time`, {
      method: 'PUT',
      body: { scheduled_at },
    })
    emit('update', t)
    editingId.value = null
    toast.show(automatic ? `${gameLabel(m)} wieder automatisch geplant` : `${gameLabel(m)} verschoben – folgende Games angepasst`)
  } catch {
    // toast shown
  } finally {
    saving.value = false
  }
}

function ordered(m: Match) {
  const e = [...m.entries]
  return m.status === 'done' ? e.sort((x, y) => (x.placement ?? 9) - (y.placement ?? 9)) : e.sort((x, y) => x.slot - y.slot)
}
</script>

<template>
  <ol class="schedule" :class="{ big }">
    <template v-for="(m, i) in list" :key="m.id">
    <li v-if="breakBefore(i) > 0" class="pause row gap-8">
      <span class="icon">coffee</span>Pause · {{ breakBefore(i) }} min
    </li>
    <li v-else-if="breakBefore(i) < 0" class="pause overlap row gap-8">
      <span class="icon">warning</span>Überschneidung · {{ -breakBefore(i) }} min früher als üblich
    </li>
    <li class="game" :class="[m.status, { next: m.id === nextId }]">
      <div class="when stack">
        <span class="time monospace">{{ m.scheduled_at ? formatTime(m.scheduled_at) : '--:--' }}</span>
        <span class="num">
          <span v-if="m.time_fixed" class="icon pin" title="Zeit von Hand festgelegt – folgende Games richten sich danach">push_pin</span>{{ gameLabel(m) }}
        </span>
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
        <form v-if="editable && editingId === m.id" class="edit row gap-8 wrap" @submit.prevent="saveTime(m)">
          <label :for="`t-${m.id}`" class="small">Neue Startzeit</label>
          <input :id="`t-${m.id}`" v-model="editTime" class="input time-input" type="time" required>
          <KgButton type="submit" icon="check" :loading="saving">Speichern</KgButton>
          <KgButton v-if="m.time_fixed" variant="opaque" color="warning" icon="restart_alt" :disabled="saving" @click="saveTime(m, true)">
            Automatisch
          </KgButton>
          <KgButton variant="outlined" :disabled="saving" @click="editingId = null">Abbrechen</KgButton>
          <p class="small hint">Alle folgenden Games verschieben sich mit.</p>
        </form>
      </div>
      <button
        v-if="editable && editingId !== m.id"
        class="move"
        :title="`${gameLabel(m)} verschieben`"
        :aria-label="`${gameLabel(m)} verschieben`"
        @click="startEdit(m)"
      >
        <span class="icon">edit_calendar</span>
      </button>
    </li>
    </template>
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
.pin { color: var(--warning); font-size: 14px; margin-right: 2px; vertical-align: -2px; }
.pause {
  align-items: center;
  border: 2px dashed var(--warning);
  border-radius: 12px;
  color: var(--warning);
  font-weight: 500;
  justify-content: center;
  padding: 6px 12px;
}
.pause .icon { font-size: 20px; }
.pause.overlap { border-color: var(--error); color: var(--error); }
.edit { align-items: center; border-top: 1px solid var(--line); margin-top: 8px; padding-top: 10px; }
.time-input { padding: 6px 10px; width: 120px; }
.hint { flex-basis: 100%; }
.move {
  align-items: center;
  align-self: center;
  background: none;
  border: none;
  border-radius: 50%;
  color: var(--text);
  cursor: pointer;
  display: flex;
  flex-shrink: 0;
  padding: 8px;
}
.move:hover { background: var(--surface-hover); color: var(--primary); }

.big .game { padding: 16px 24px; gap: 24px; }
.big .when { width: 100px; }
.big .time { font-size: 2rem; }
.big .num { font-size: 0.875rem; }
.big .round { font-size: 1.25rem; }
.big .p { font-size: 1.125rem; padding: 4px 14px; max-width: 320px; }
</style>
