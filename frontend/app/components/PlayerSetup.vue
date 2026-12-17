<script setup lang="ts">
import type { Player, Tournament } from '~/types'

const props = defineProps<{ tournament: Tournament; editable: boolean }>()
const emit = defineEmits<{ update: [Tournament] }>()
const { api } = useApi()

const search = ref('')
const busy = ref(false)
const newTag = ref('')
const newName = ref('')
const newClass = ref('')

const seeded = computed(() =>
  props.tournament.players.filter((p) => p.seed != null).sort((a, b) => a.seed! - b.seed!),
)
const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  const list = [...props.tournament.players].sort((a, b) => a.gamertag.localeCompare(b.gamertag, 'de'))
  if (!q) return list
  return list.filter((p) =>
    [p.gamertag, p.real_name, p.school_class].some((v) => v?.toLowerCase().includes(q)),
  )
})

const base = computed(() => `/tournaments/${props.tournament.id}`)

async function run(fn: () => Promise<Tournament>) {
  busy.value = true
  try {
    emit('update', await fn())
  } catch {
    // toast shown by useApi
  } finally {
    busy.value = false
  }
}

function saveSeeds(ids: number[]) {
  return run(() => api<Tournament>(`${base.value}/seeds`, { method: 'PUT', body: { player_ids: ids } }))
}

function toggleSeed(p: Player) {
  const ids = seeded.value.map((s) => s.id)
  saveSeeds(p.seed != null ? ids.filter((id) => id !== p.id) : [...ids, p.id])
}

function move(index: number, delta: number) {
  const ids = seeded.value.map((s) => s.id)
  const j = index + delta
  if (j < 0 || j >= ids.length) return
  ;[ids[index], ids[j]] = [ids[j]!, ids[index]!]
  saveSeeds(ids)
}

function addPlayer() {
  if (!newTag.value.trim()) return
  run(async () => {
    const t = await api<Tournament>(`${base.value}/players`, {
      method: 'POST',
      body: { gamertag: newTag.value.trim(), real_name: newName.value.trim() || null, school_class: newClass.value.trim() || null },
    })
    newTag.value = newName.value = newClass.value = ''
    return t
  })
}

function removePlayer(p: Player) {
  if (!confirm(`${p.gamertag} aus dem Turnier entfernen?`)) return
  run(() => api<Tournament>(`${base.value}/players/${p.id}`, { method: 'DELETE' }))
}
</script>

<template>
  <div class="layout">
    <KgCard padding="md" class="stack gap-16 seeds">
      <SectionHeader
        icon="star"
        title="Gesetzte Spieler"
        :subtitle="editable ? 'Die besten Spieler werden so verteilt, dass sie sich möglichst spät treffen.' : 'Topspieler des Turniers'"
      />
      <p v-if="!seeded.length" class="empty small">
        {{ editable ? 'Klicke bei einem Spieler auf den Stern, um ihn zu setzen.' : 'Keine gesetzten Spieler.' }}
      </p>
      <ol class="seed-list">
        <li v-for="(p, i) in seeded" :key="p.id" class="row gap-8">
          <span class="seed-no monospace">{{ p.seed }}</span>
          <div class="stack grow">
            <span class="tag"><PlayerLink :player="p" /></span>
            <span class="small muted ellipsis">{{ p.real_name }}</span>
          </div>
          <template v-if="editable">
            <button class="mini" :disabled="busy || i === 0" aria-label="Nach oben" @click="move(i, -1)"><span class="icon">arrow_upward</span></button>
            <button class="mini" :disabled="busy || i === seeded.length - 1" aria-label="Nach unten" @click="move(i, 1)"><span class="icon">arrow_downward</span></button>
            <button class="mini" :disabled="busy" aria-label="Nicht mehr setzen" @click="toggleSeed(p)"><span class="icon">close</span></button>
          </template>
        </li>
      </ol>
    </KgCard>

    <KgCard padding="md" class="stack gap-16">
      <SectionHeader icon="group" title="Spieler" :subtitle="`${tournament.players.length} von max. 32`">
        <input v-model="search" class="input search" placeholder="Suchen …" type="search">
      </SectionHeader>

      <ul class="players">
        <li v-for="p in filtered" :key="p.id" class="row gap-12" :class="{ seeded: p.seed != null }">
          <button
            class="star"
            :class="{ on: p.seed != null }"
            :disabled="!editable || busy"
            :aria-label="p.seed != null ? 'Nicht mehr setzen' : 'Als Topspieler setzen'"
            :title="editable ? (p.seed != null ? 'Nicht mehr setzen' : 'Als Topspieler setzen') : undefined"
            @click="toggleSeed(p)"
          >
            <span class="icon" :class="{ outlined: p.seed == null }">star</span>
          </button>
          <div class="stack grow">
            <span class="tag"><PlayerLink :player="p" /></span>
            <span class="small muted ellipsis">{{ p.real_name ?? '–' }}</span>
          </div>
          <span v-if="p.school_class" class="chip neutral">{{ p.school_class }}</span>
          <button v-if="editable" class="mini" :disabled="busy" aria-label="Entfernen" @click="removePlayer(p)">
            <span class="icon">delete</span>
          </button>
        </li>
      </ul>

      <form v-if="editable && tournament.players.length < 32" class="add row gap-8 wrap" @submit.prevent="addPlayer">
        <input v-model="newTag" class="input grow" placeholder="Gamertag *" maxlength="100" required>
        <input v-model="newName" class="input grow" placeholder="Name" maxlength="200">
        <input v-model="newClass" class="input cls" placeholder="Klasse" maxlength="50">
        <KgButton type="submit" variant="opaque" icon="person_add" :disabled="busy">Hinzufügen</KgButton>
      </form>
    </KgCard>
  </div>
</template>

<style scoped>
.layout {
  align-items: start;
  display: grid;
  gap: 24px;
  grid-template-columns: minmax(0, 380px) minmax(0, 1fr);
}
.seeds { position: sticky; top: 24px; }
.empty {
  border: 2px dashed var(--line);
  border-radius: 12px;
  padding: 16px;
  text-align: center;
}
.seed-list, .players { list-style: none; margin: 0; padding: 0; }
.seed-list li, .players li {
  border-radius: 8px;
  padding: 8px;
}
.seed-list li { background: var(--primary-soft); margin-bottom: 6px; }
.seed-no {
  align-items: center;
  background: var(--primary);
  border-radius: 8px;
  color: #fff;
  display: flex;
  flex-shrink: 0;
  font-weight: 600;
  height: 32px;
  justify-content: center;
  width: 32px;
}
.players { display: grid; gap: 4px 16px; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); }
.players li { border-bottom: 1px solid var(--line); border-radius: 0; }
.tag { color: var(--heading); font-weight: 600; min-width: 0; overflow: hidden; }
.small { font-size: 0.8125rem; }
.search { max-width: 220px; padding: 8px 12px; }
.cls { width: 110px; }

.mini, .star {
  align-items: center;
  background: none;
  border: none;
  border-radius: 50%;
  color: var(--text);
  cursor: pointer;
  display: flex;
  flex-shrink: 0;
  padding: 6px;
  transition: 0.2s;
}
.mini .icon { font-size: 20px; }
.mini:hover:not(:disabled), .star:hover:not(:disabled) { background: var(--surface-hover); }
.mini:disabled { cursor: default; opacity: 0.3; }
.star:disabled { cursor: default; }
.star.on { color: var(--gold); }
.add { border-top: 1px solid var(--line); padding-top: 16px; }

@media screen and (max-width: 1100px) {
  .layout { grid-template-columns: 1fr; }
  .seeds { position: static; }
}
</style>
