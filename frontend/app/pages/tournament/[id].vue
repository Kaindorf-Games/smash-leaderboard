<script setup lang="ts">
import type { Match, Player, Tournament } from '~/types'

const route = useRoute()
const router = useRouter()
const id = computed(() => Number(route.params.id))
const { isAdmin } = useAdmin()
const { api } = useApi()
const toast = useToast()
const presentation = usePresentation()
const liveStatus = useLiveStatus()

provide(TOURNAMENT_ID, id.value)

const { data: tournament, error, refresh } = await useFetch<Tournament>(() => `/api/tournaments/${id.value}`, {
  key: computed(() => `tournament-${id.value}`),
})
if (error.value?.statusCode === 404) {
  throw createError({ statusCode: 404, statusMessage: 'Turnier nicht gefunden', fatal: true })
}

const players = computed(() => new Map<number, Player>((tournament.value?.players ?? []).map((p) => [p.id, p])))
const hasBracket = computed(() => (tournament.value?.rounds.length ?? 0) > 0)
const hasSwaps = computed(() =>
  (tournament.value?.rounds ?? []).some((r) => r.matches.some((m) => m.entries.some((e) => e.swapped_with != null))),
)

type Tab = 'bracket' | 'schedule' | 'standings' | 'players'
const TABS: Tab[] = ['bracket', 'schedule', 'standings', 'players']
const tab = computed<Tab>({
  get() {
    const q = route.query.tab as Tab
    if (TABS.includes(q) && (hasBracket.value || q === 'players' || q === 'schedule')) return q
    return hasBracket.value ? 'bracket' : 'players'
  },
  set(v) {
    router.replace({ query: { ...route.query, tab: v } })
  },
})

const progress = computed(() => {
  const all = tournament.value ? games(tournament.value) : []
  return { done: all.filter((m) => m.status === 'done').length, total: all.length }
})
const champion = computed(() => {
  const s = tournament.value?.standings.find((x) => x.rank === 1)
  return s ? players.value.get(s.player_id) : undefined
})

// --- live updates ------------------------------------------------------------

const dialogOpen = ref(false)
const busy = ref(false)

async function reload() {
  await refresh()
  if (error.value?.statusCode === 404) {
    toast.show('Dieses Turnier wurde gelöscht', 'warning')
    presentation.value = false
    await navigateTo('/')
  }
}

useLive((e) => {
  if (e === 'all' || e === id.value) reload()
})

// Fallback while the WebSocket is down: poll every 15 s.
let poll: ReturnType<typeof setInterval> | undefined
onMounted(() => {
  poll = setInterval(() => {
    if (liveStatus.value !== 'live' && !dialogOpen.value && !busy.value && document.visibilityState === 'visible') reload()
  }, 15_000)
})
onBeforeUnmount(() => clearInterval(poll))

// --- admin actions -----------------------------------------------------------

function apply(t: Tournament) {
  tournament.value = t
}

async function act(fn: () => Promise<Tournament>, success?: string) {
  busy.value = true
  try {
    apply(await fn())
    if (success) toast.show(success)
    return true
  } catch {
    return false
  } finally {
    busy.value = false
  }
}

async function generate() {
  if (hasBracket.value && !confirm('Turnierbaum neu auslosen? Alle eingetragenen Ergebnisse gehen verloren.')) return
  if (await act(() => api<Tournament>(`/tournaments/${id.value}/bracket`, { method: 'POST' }), 'Turnierbaum erstellt')) {
    tab.value = 'bracket'
  }
}

async function resetBracket() {
  if (!confirm('Turnierbaum löschen und zurück zur Spielerauswahl? Alle Ergebnisse gehen verloren.')) return
  if (await act(() => api<Tournament>(`/tournaments/${id.value}/bracket`, { method: 'DELETE' }), 'Turnierbaum gelöscht')) {
    tab.value = 'players'
  }
}

async function removeTournament() {
  if (!tournament.value || !confirm(`Turnier „${tournament.value.name}“ endgültig löschen?`)) return
  try {
    await api(`/tournaments/${id.value}`, { method: 'DELETE' })
    toast.show('Turnier gelöscht')
    await navigateTo('/')
  } catch {
    // toast shown
  }
}

// --- results -----------------------------------------------------------------

const editing = ref<Match | null>(null)
const editingTitle = computed(() => {
  const m = editing.value
  const t = tournament.value
  if (!m || !t) return ''
  const name = m.round === t.rounds.length ? 'Finale' : roundName(t, m.round)
  return `${name} · ${gameLabel(m)}${m.scheduled_at ? ` · ${formatTime(m.scheduled_at)}` : ''}`
})

function openMatch(m: Match) {
  editing.value = m
  dialogOpen.value = true
}

async function saveResult(ranking: number[]) {
  const m = editing.value
  if (!m) return
  const ok = await act(() =>
    api<Tournament>(`/tournaments/${id.value}/matches/${m.id}/result`, { method: 'PUT', body: { ranking } }),
  )
  if (ok) {
    dialogOpen.value = false
    if (tournament.value?.status === 'finished') toast.show(`🏆 ${champion.value?.gamertag} gewinnt das Turnier!`)
    else toast.show('Ergebnis gespeichert')
  }
}

async function resetResult() {
  const m = editing.value
  if (!m) return
  const ok = await act(
    () => api<Tournament>(`/tournaments/${id.value}/matches/${m.id}/result`, { method: 'DELETE' }),
    'Ergebnis gelöscht',
  )
  if (ok) dialogOpen.value = false
}

// --- fullscreen spectator mode ----------------------------------------------

async function enterPresentation() {
  presentation.value = true
  try {
    await document.documentElement.requestFullscreen?.()
  } catch {
    // Fullscreen can be refused (e.g. iframe); the presentation view still works.
  }
}

async function exitPresentation() {
  presentation.value = false
  if (document.fullscreenElement) await document.exitFullscreen().catch(() => {})
}

function onFullscreenChange() {
  // Leaving browser fullscreen (Esc / F11) also leaves the presentation view.
  if (!document.fullscreenElement) presentation.value = false
}
onMounted(() => document.addEventListener('fullscreenchange', onFullscreenChange))
onBeforeUnmount(() => {
  document.removeEventListener('fullscreenchange', onFullscreenChange)
  presentation.value = false
})

useHead({ title: () => `${tournament.value?.name ?? 'Turnier'} – Kaindorf Games Smash` })
</script>

<template>
  <div>
  <PresentationView v-if="tournament && presentation" :tournament="tournament" :players="players" @exit="exitPresentation" />

  <main v-else-if="tournament" class="page" :class="{ wide: tab === 'bracket' }">
    <div class="stack gap-32">
      <div class="row gap-24 wrap between">
        <div class="stack gap-8 grow">
          <p class="overline">Super Smash Bros. Ultimate</p>
          <h2>{{ tournament.name }}</h2>
          <div class="row gap-8 wrap">
            <span class="chip" :class="statusChip[tournament.status]">{{ statusLabel[tournament.status] }}</span>
            <span class="chip neutral"><span class="icon">group</span>{{ tournament.players.length }} Spieler</span>
            <span class="chip neutral"><span class="icon">sports_esports</span>{{ formatLabel(tournament) }}</span>
            <span v-if="tournament.start_time" class="chip neutral">
              <span class="icon">schedule</span>Start {{ formatDateTime(tournament.start_time) }} · alle {{ tournament.match_interval }} min
            </span>
            <span v-if="hasBracket" class="chip neutral">
              <span class="icon">scoreboard</span>{{ progress.done }} / {{ progress.total }} Games gespielt
            </span>
            <span v-if="champion" class="chip primary"><span class="icon">trophy</span>Sieger: {{ champion.gamertag }}</span>
          </div>
        </div>

        <div class="row gap-8 wrap">
          <KgButton variant="opaque" color="secondary" icon="fullscreen" @click="enterPresentation">Vollbild</KgButton>
          <template v-if="isAdmin">
            <KgButton
              v-if="!hasBracket"
              icon="account_tree"
              :loading="busy"
              :disabled="tournament.players.length < 2"
              @click="generate"
            >
              Turnierbaum erstellen
            </KgButton>
            <template v-else>
              <KgButton variant="opaque" color="warning" icon="shuffle" :loading="busy" @click="generate">Neu auslosen</KgButton>
              <KgButton variant="outlined" icon="group" :disabled="busy" @click="resetBracket">Spieler bearbeiten</KgButton>
            </template>
            <KgButton variant="opaque" color="error" icon="delete" :disabled="busy" aria-label="Turnier löschen" @click="removeTournament" />
          </template>
        </div>
      </div>

      <div class="tabs row gap-4" role="tablist">
        <button v-if="hasBracket" role="tab" :class="{ active: tab === 'bracket' }" @click="tab = 'bracket'">
          <span class="icon">account_tree</span>Turnierbaum
        </button>
        <button v-if="hasBracket || isAdmin" role="tab" :class="{ active: tab === 'schedule' }" @click="tab = 'schedule'">
          <span class="icon">schedule</span>Spielplan
        </button>
        <button v-if="hasBracket" role="tab" :class="{ active: tab === 'standings' }" @click="tab = 'standings'">
          <span class="icon">leaderboard</span>Rangliste
        </button>
        <button role="tab" :class="{ active: tab === 'players' }" @click="tab = 'players'">
          <span class="icon">group</span>Spieler
        </button>
      </div>

      <template v-if="tab === 'bracket' && hasBracket">
        <BracketView :tournament="tournament" :players="players" :editable="isAdmin" @edit="openMatch" />
        <p class="small legend">
          <span class="icon">info</span>
          Pro Game spielen bis zu {{ tournament.players_per_match }} Spieler,
          {{ tournament.advance_per_match === 1 ? 'nur der Sieger kommt' : `die Plätze 1–${tournament.advance_per_match} kommen` }} weiter.
          Matches mit höchstens {{ tournament.advance_per_match }} {{ tournament.advance_per_match === 1 ? 'Spieler sind' : 'Spielern sind' }} Freilose. <span class="seed-demo monospace">#1</span> = gesetzter Spieler.
          <template v-if="hasSwaps">
            <span class="swap-demo"><span class="icon">swap_horiz</span>Name</span> = vom Admin getauscht, vorher spielte hier „Name“.
          </template>
          <template v-if="isAdmin">Klick auf einen Namen zeigt Details.</template>
        </p>
      </template>

      <div v-else-if="tab === 'schedule'" class="stack gap-24">
        <ScheduleSettings v-if="isAdmin" :tournament="tournament" @update="apply" />
        <KgCard v-if="!tournament.start_time && hasBracket" padding="sm" class="row gap-12 notice">
          <span class="icon">schedule</span>
          <p>{{ isAdmin ? 'Lege oben eine Startzeit fest, dann bekommt jedes Game eine Uhrzeit.' : 'Die Startzeit steht noch nicht fest.' }}</p>
        </KgCard>
        <ScheduleList v-if="hasBracket" :tournament="tournament" :players="players" :editable="isAdmin" @update="apply" />
      </div>

      <StandingsTable
        v-else-if="tab === 'standings' && hasBracket"
        :standings="tournament.standings"
        :players="players"
        :rounds="tournament.rounds"
        :finished="tournament.status === 'finished'"
      />

      <template v-else>
        <KgCard v-if="!hasBracket && !isAdmin" padding="sm" class="row gap-12 notice">
          <span class="icon">hourglass_top</span>
          <p>Der Turnierbaum wird gerade vorbereitet. Hier sind schon alle angemeldeten Spieler.</p>
        </KgCard>
        <KgCard v-if="hasBracket && isAdmin" padding="sm" class="row gap-12 notice">
          <span class="icon">lock</span>
          <p>Der Turnierbaum ist erstellt. Um Spieler oder die Setzliste zu ändern, klicke auf „Spieler bearbeiten“ (setzt den Baum zurück).</p>
        </KgCard>
        <FormatSettings v-if="isAdmin && !hasBracket" :tournament="tournament" @update="apply" />
        <PlayerSetup :tournament="tournament" :editable="isAdmin && !hasBracket" @update="apply" />
      </template>
    </div>

    <ResultDialog
      v-model="dialogOpen"
      :match="editing"
      :title="editingTitle"
      :players="players"
      :is-final="!!editing && editing.round === tournament.rounds.length"
      :advance="tournament.advance_per_match"
      :busy="busy"
      @save="saveResult"
      @reset="resetResult"
    />
  </main>

  <PlayerDialog v-if="tournament" :tournament="tournament" :players="players" @update="apply" />
  </div>
</template>

<style scoped>
.tabs {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 4px;
  width: fit-content !important;
  flex-wrap: wrap;
}
.tabs button {
  align-items: center;
  background: none;
  border: none;
  border-radius: 8px;
  color: var(--text);
  cursor: pointer;
  display: flex;
  font: inherit;
  font-weight: 500;
  gap: 8px;
  padding: 8px 16px;
  transition: 0.2s;
}
.tabs button .icon { font-size: 20px; }
.tabs button:hover { background: var(--surface-hover); }
.tabs button.active { background: var(--secondary-soft); color: var(--secondary); }
.notice { align-items: center; }
.notice .icon { color: var(--warning); }
.legend { align-items: center; display: flex; flex-wrap: wrap; gap: 6px; }
.legend .icon { font-size: 18px; }
.swap-demo {
  align-items: center;
  background: color-mix(in srgb, var(--warning) 16%, transparent);
  border-radius: 6px;
  color: var(--warning);
  display: inline-flex;
  font-size: 0.75rem;
  font-weight: 600;
  padding: 0 6px 0 2px;
}
.legend .swap-demo .icon { font-size: 16px; }
.seed-demo {
  background: var(--primary-soft);
  border-radius: 6px;
  color: var(--primary);
  font-size: 0.75rem;
  font-weight: 600;
  padding: 0 6px;
}
</style>
