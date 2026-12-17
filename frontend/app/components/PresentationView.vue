<script setup lang="ts">
import type { Player, Tournament } from '~/types'

const props = defineProps<{ tournament: Tournament; players: Map<number, Player> }>()
const emit = defineEmits<{ exit: [] }>()

type View = 'bracket' | 'schedule' | 'standings'
const views: { id: View; label: string; icon: string }[] = [
  { id: 'bracket', label: 'Turnierbaum', icon: 'account_tree' },
  { id: 'schedule', label: 'Spielplan', icon: 'schedule' },
  { id: 'standings', label: 'Rangliste', icon: 'leaderboard' },
]
const view = ref<View>('bracket')
const auto = ref(true)
const CYCLE_SECONDS = 20

const liveStatus = useLiveStatus()
const now = ref(new Date())
const next = computed(() => readyGames(props.tournament)[0])
const champion = computed(() => {
  const s = props.tournament.standings.find((x) => x.rank === 1)
  return s ? props.players.get(s.player_id) : undefined
})

// Hide the controls when the mouse rests, so the beamer shows a clean picture.
const idle = ref(false)
let idleTimer: ReturnType<typeof setTimeout> | undefined
function wake() {
  idle.value = false
  clearTimeout(idleTimer)
  idleTimer = setTimeout(() => (idle.value = true), 3000)
}

let clock: ReturnType<typeof setInterval> | undefined
let cycle: ReturnType<typeof setInterval> | undefined
function restartCycle() {
  clearInterval(cycle)
  if (!auto.value) return
  cycle = setInterval(() => {
    const i = views.findIndex((v) => v.id === view.value)
    view.value = views[(i + 1) % views.length]!.id
  }, CYCLE_SECONDS * 1000)
}
watch(auto, restartCycle)

function pick(v: View) {
  view.value = v
  restartCycle()
}

onMounted(() => {
  clock = setInterval(() => (now.value = new Date()), 1000)
  restartCycle()
  wake()
})
onBeforeUnmount(() => {
  clearInterval(clock)
  clearInterval(cycle)
  clearTimeout(idleTimer)
})

const clockText = computed(() => now.value.toLocaleTimeString('de-AT', { hour: '2-digit', minute: '2-digit', timeZone: TIME_ZONE }))
</script>

<template>
  <div class="presentation" :class="{ idle }" @mousemove="wake">
    <header class="row gap-24 between">
      <div class="row gap-16 grow title">
        <div class="logo-mark"><span class="icon">sports_esports</span></div>
        <div class="stack">
          <p class="overline">Kaindorf Games · Super Smash Bros. Ultimate</p>
          <h3 class="ellipsis">{{ tournament.name }}</h3>
        </div>
      </div>

      <div v-if="champion" class="banner row gap-12">
        <span class="icon gold">trophy</span>
        <div class="stack"><span class="caption">Sieger</span><h4>{{ champion.gamertag }}</h4></div>
      </div>
      <div v-else-if="next" class="banner row gap-12">
        <span class="icon">play_circle</span>
        <div class="stack">
          <span class="caption">Als Nächstes · {{ gameLabel(next) }}<template v-if="next.scheduled_at"> · {{ formatTime(next.scheduled_at) }}</template></span>
          <span class="next-players ellipsis">
            {{ next.entries.map((e) => players.get(e.player_id)?.gamertag).join(' · ') }}
          </span>
        </div>
      </div>

      <div class="stack clock-box">
        <span class="clock monospace">{{ clockText }}</span>
        <span class="live row gap-4" :class="`is-${liveStatus}`"><span class="dot" />{{ liveStatus === 'live' ? 'Live' : 'Offline' }}</span>
      </div>
    </header>

    <section class="body">
      <FitToScreen v-if="view === 'bracket'" :key="'b'">
        <BracketView :tournament="tournament" :players="players" :editable="false" fit />
      </FitToScreen>
      <div v-else-if="view === 'schedule'" class="scroll">
        <ScheduleList :tournament="tournament" :players="players" upcoming-only :limit="8" big />
      </div>
      <div v-else class="scroll">
        <StandingsTable
          :standings="tournament.standings"
          :players="players"
          :rounds="tournament.rounds"
          :finished="tournament.status === 'finished'"
        />
      </div>
    </section>

    <nav class="controls row gap-8">
      <button v-for="v in views" :key="v.id" :class="{ active: view === v.id }" @click="pick(v.id)">
        <span class="icon">{{ v.icon }}</span>{{ v.label }}
      </button>
      <span class="sep" />
      <button :class="{ active: auto }" :title="`Alle ${CYCLE_SECONDS} s wechseln`" @click="auto = !auto">
        <span class="icon">{{ auto ? 'autoplay' : 'pause_circle' }}</span>Auto
      </button>
      <button class="exit" @click="emit('exit')"><span class="icon">fullscreen_exit</span>Beenden</button>
    </nav>
  </div>
</template>

<style scoped>
.presentation {
  background: var(--bg);
  display: flex;
  flex-direction: column;
  gap: 24px;
  height: 100vh;
  overflow: hidden;
  padding: 24px 32px 16px;
}
.presentation.idle { cursor: none; }
header { flex-shrink: 0; }
.title { min-width: 0; }
.logo-mark {
  align-items: center;
  background: var(--primary);
  border-radius: 14px;
  color: #fff;
  display: flex;
  flex-shrink: 0;
  height: 56px;
  justify-content: center;
  width: 56px;
}
.logo-mark .icon { font-size: 32px; }
.banner {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 16px;
  box-shadow: var(--shadow);
  max-width: 45%;
  min-width: 0;
  outline: 2px solid var(--secondary);
  padding: 10px 20px;
}
.banner > .icon { color: var(--secondary); font-size: 36px; }
.banner .gold { color: var(--gold); }
.banner .stack { min-width: 0; }
.caption { color: var(--text); font-size: 0.8125rem; font-weight: 500; letter-spacing: 0.06em; text-transform: uppercase; }
.next-players { color: var(--heading); font-size: 1.125rem; font-weight: 600; }
.clock-box { align-items: flex-end; flex-shrink: 0; }
.clock { color: var(--heading); font-size: 2.5rem; font-weight: 600; line-height: 1; }
.live { align-items: center; color: var(--text); font-size: 0.8125rem; font-weight: 500; }
.dot { background: var(--warning); border-radius: 50%; height: 8px; width: 8px; }
.live.is-live .dot { background: var(--secondary); }

.body { display: flex; flex: 1; min-height: 0; }
.scroll { flex: 1; margin: 0 auto; max-width: 1200px; overflow: auto; }

.controls {
  align-self: center;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  box-shadow: var(--shadow);
  flex-shrink: 0;
  padding: 4px;
  transition: opacity 0.4s;
}
.idle .controls { opacity: 0; }
.controls button {
  align-items: center;
  background: none;
  border: none;
  border-radius: 10px;
  color: var(--text);
  cursor: pointer;
  display: flex;
  font: inherit;
  font-weight: 500;
  gap: 6px;
  padding: 8px 14px;
}
.controls button .icon { font-size: 20px; }
.controls button:hover { background: var(--surface-hover); }
.controls button.active { background: var(--secondary-soft); color: var(--secondary); }
.controls .exit:hover { background: var(--error-soft); color: var(--error); }
.sep { background: var(--line); height: 24px; width: 1px; }
</style>
