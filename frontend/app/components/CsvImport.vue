<script setup lang="ts">
import type { Tournament } from '~/types'

const { api } = useApi()
const toast = useToast()

const name = ref(`Smash Turnier ${new Date().toLocaleDateString('de-AT')}`)
const file = ref<File | null>(null)
const dragging = ref(false)
const loading = ref(false)
const input = ref<HTMLInputElement>()

function pick(files: FileList | null | undefined) {
  const f = files?.[0]
  if (!f) return
  if (!/\.(csv|txt)$/i.test(f.name)) {
    toast.show('Bitte eine CSV-Datei auswählen', 'error')
    return
  }
  file.value = f
}

function onDrop(e: DragEvent) {
  dragging.value = false
  pick(e.dataTransfer?.files)
}

async function submit() {
  if (!file.value || !name.value.trim()) return
  loading.value = true
  try {
    const form = new FormData()
    form.append('name', name.value.trim())
    form.append('file', file.value)
    const t = await api<Tournament>('/tournaments/import', { method: 'POST', body: form })
    toast.show(`${t.player_count} Spieler importiert`)
    await refreshNuxtData('tournaments')
    await navigateTo(`/tournament/${t.id}`)
  } catch {
    // toast already shown
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <KgCard padding="lg">
    <form class="stack gap-24" @submit.prevent="submit">
      <SectionHeader icon="upload_file" title="Neues Turnier" subtitle="Spielerliste als CSV hochladen (max. 32 Spieler)" />

      <div class="field">
        <label for="t-name">Turniername</label>
        <input id="t-name" v-model="name" class="input" maxlength="200" required>
      </div>

      <div
        class="drop"
        :class="{ dragging, filled: !!file }"
        role="button"
        tabindex="0"
        @click="input?.click()"
        @keydown.enter.prevent="input?.click()"
        @dragover.prevent="dragging = true"
        @dragleave.prevent="dragging = false"
        @drop.prevent="onDrop"
      >
        <span class="icon big-icon">{{ file ? 'description' : 'cloud_upload' }}</span>
        <h6 v-if="file">{{ file.name }}</h6>
        <h6 v-else>CSV hierher ziehen oder klicken</h6>
        <p class="small">
          Erkannt werden u. a. die Spalten <b>player_name</b>, <b>Name</b> und <b>Klasse</b>
          (Export der Turnier-Plattform) oder einfach ein Name pro Zeile.
        </p>
        <input ref="input" type="file" accept=".csv,.txt,text/csv" hidden @change="pick(($event.target as HTMLInputElement).files)">
      </div>

      <KgButton type="submit" icon="add" big :disabled="!file || !name.trim()" :loading="loading">
        Turnier erstellen
      </KgButton>
    </form>
  </KgCard>
</template>

<style scoped>
.drop {
  align-items: center;
  border: 2px dashed var(--line);
  border-radius: 16px;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 32px 24px;
  text-align: center;
  transition: 0.25s;
}
.drop:hover, .drop:focus-visible, .drop.dragging {
  background: var(--primary-soft);
  border-color: var(--primary);
  outline: none;
}
.drop.filled { border-style: solid; border-color: var(--secondary); }
.big-icon { color: var(--primary); font-size: 40px; }
.drop.filled .big-icon { color: var(--secondary); }
</style>
