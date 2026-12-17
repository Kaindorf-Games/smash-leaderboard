<script setup lang="ts">
import type { Tournament } from '~/types'

const props = defineProps<{ tournament: Tournament }>()
const emit = defineEmits<{ update: [Tournament] }>()
const { api } = useApi()
const toast = useToast()

const start = ref(toLocalInput(props.tournament.start_time))
const interval = ref(props.tournament.match_interval)
const busy = ref(false)

// Follow changes made elsewhere (live updates) unless the admin is editing.
watch(
  () => [props.tournament.start_time, props.tournament.match_interval] as const,
  ([st, iv]) => {
    if (busy.value) return
    start.value = toLocalInput(st)
    interval.value = iv
  },
)

const dirty = computed(
  () => start.value !== toLocalInput(props.tournament.start_time) || interval.value !== props.tournament.match_interval,
)
const gameCount = computed(() => games(props.tournament).length)
// The final's saved time already includes games moved by hand (breaks).
const endTime = computed(() => formatTime(games(props.tournament).at(-1)?.scheduled_at))

async function save(clear = false) {
  busy.value = true
  try {
    const t = await api<Tournament>(`/tournaments/${props.tournament.id}`, {
      method: 'PATCH',
      body: {
        start_time: clear || !start.value ? null : fromLocalInput(start.value),
        match_interval: interval.value,
      },
    })
    emit('update', t)
    if (clear) start.value = ''
    toast.show(clear ? 'Startzeit entfernt' : 'Zeitplan gespeichert')
  } catch {
    // toast shown
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <KgCard padding="md" class="stack gap-16">
    <SectionHeader icon="schedule" title="Zeitplan" subtitle="Ab der Startzeit beginnt alle paar Minuten ein Game. Für eine Pause einzelne Games unten mit dem Kalender-Symbol verschieben – alle folgenden rücken nach." />
    <form class="row gap-16 wrap fields" @submit.prevent="save()">
      <div class="field">
        <label for="st">Turnierbeginn</label>
        <input id="st" v-model="start" class="input" type="datetime-local">
      </div>
      <div class="field">
        <label for="iv">Minuten pro Game</label>
        <input id="iv" v-model.number="interval" class="input small" type="number" min="1" max="180" required>
      </div>
      <div class="row gap-8 actions">
        <KgButton type="submit" icon="save" :loading="busy" :disabled="!dirty || !interval">Speichern</KgButton>
        <KgButton v-if="tournament.start_time" variant="outlined" icon="close" :disabled="busy" @click="save(true)">
          Entfernen
        </KgButton>
      </div>
    </form>
    <p v-if="endTime" class="small">
      {{ gameCount }} Games · letztes Game (Finale) um <b>{{ endTime }}</b>
    </p>
  </KgCard>
</template>

<style scoped>
.fields { align-items: flex-end; }
.small { width: 140px; }
.actions { padding-bottom: 2px; }
</style>
