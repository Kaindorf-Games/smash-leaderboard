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
const endTime = computed(() => {
  if (!start.value || !gameCount.value) return ''
  const end = new Date(fromLocalInput(start.value)).getTime() + (gameCount.value - 1) * interval.value * 60_000
  return formatTime(new Date(end).toISOString())
})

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
    <SectionHeader icon="schedule" title="Zeitplan" subtitle="Ab der Startzeit beginnt alle paar Minuten ein Game (Freilose werden übersprungen)." />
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
