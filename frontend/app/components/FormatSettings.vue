<script setup lang="ts">
import type { Tournament } from '~/types'

const props = defineProps<{ tournament: Tournament }>()
const emit = defineEmits<{ update: [Tournament] }>()
const { api } = useApi()
const toast = useToast()

const size = ref(props.tournament.players_per_match)
const advance = ref(props.tournament.advance_per_match)
const busy = ref(false)

watch(
  () => [props.tournament.players_per_match, props.tournament.advance_per_match] as const,
  ([g, a]) => {
    if (busy.value) return
    size.value = g
    advance.value = a
  },
)

const sizes = Array.from({ length: MAX_PLAYERS_PER_MATCH - 1 }, (_, i) => i + 2)
const advances = computed(() => advanceOptions(size.value))
// Keep "advance" valid when the game size changes: closest allowed value.
watch(size, (g) => {
  if (advances.value.includes(advance.value)) return
  advance.value = advances.value.reduce((best, a) => (Math.abs(a - advance.value) < Math.abs(best - advance.value) ? a : best))
})

const dirty = computed(
  () => size.value !== props.tournament.players_per_match || advance.value !== props.tournament.advance_per_match,
)

const preview = computed(() => {
  const n = props.tournament.players.length
  const shape = bracketShape(n, size.value, advance.value)
  if (!shape.length) return ''
  const parts = shape.map((m, i) => (i === shape.length - 1 ? 'Finale' : `${m} ${m === 1 ? 'Game' : 'Games'}`))
  return `${n} Spieler: ${parts.join(' → ')}`
})

async function save() {
  busy.value = true
  try {
    const t = await api<Tournament>(`/tournaments/${props.tournament.id}`, {
      method: 'PATCH',
      body: { players_per_match: size.value, advance_per_match: advance.value },
    })
    emit('update', t)
    toast.show('Format gespeichert')
  } catch {
    // toast shown
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <KgCard padding="md" class="stack gap-16">
    <SectionHeader
      icon="sports_esports"
      title="Format"
      subtitle="Wie viele Spieler pro Game antreten und wie viele davon weiterkommen. Gilt für alle Runden."
    />
    <form class="row gap-16 wrap fields" @submit.prevent="save">
      <div class="field">
        <label for="fmt-size">Spieler pro Game</label>
        <select id="fmt-size" v-model.number="size" class="input narrow">
          <option v-for="g in sizes" :key="g" :value="g">{{ g }}</option>
        </select>
      </div>
      <div class="field">
        <label for="fmt-adv">Kommen weiter</label>
        <select id="fmt-adv" v-model.number="advance" class="input narrow">
          <option v-for="a in advances" :key="a" :value="a">{{ a === 1 ? 'nur der Sieger' : `die besten ${a}` }}</option>
        </select>
      </div>
      <div class="actions">
        <KgButton type="submit" icon="save" :loading="busy" :disabled="!dirty">Speichern</KgButton>
      </div>
    </form>
    <p class="small">
      <span v-if="preview">{{ preview }}. </span>
      Es geht nur, was sich restlos aufteilt: Jedes spätere Game bekommt die Weiterkommenden aus
      {{ size / advance }} Games der Vorrunde.
    </p>
  </KgCard>
</template>

<style scoped>
.fields { align-items: flex-end; }
.narrow { width: 170px; }
.actions { padding-bottom: 2px; }
</style>
