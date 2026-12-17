<script setup lang="ts">
import type { TournamentSummary } from '~/types'

const { isAdmin } = useAdmin()
const { data: tournaments } = await useFetch<TournamentSummary[]>('/api/tournaments', {
  key: 'tournaments',
  default: () => [],
})

const running = computed(() => tournaments.value.filter((t) => t.status !== 'finished'))
const finished = computed(() => tournaments.value.filter((t) => t.status === 'finished'))

useHead({ title: 'Übersicht – Kaindorf Games Smash' })
</script>

<template>
  <main class="page">
    <div class="stack gap-48">
      <div class="stack gap-8">
        <p class="overline">Super Smash Bros. Ultimate</p>
        <h1>Willkommen zu den Kaindorf Games</h1>
        <p class="subtitle">4 Spieler pro Match – die besten 2 kommen weiter.</p>
      </div>

      <div class="grid" :class="{ 'with-import': isAdmin }">
        <div class="stack gap-32">
          <section class="stack gap-16">
            <SectionHeader icon="trophy" title="Laufende Turniere" />
            <p v-if="!running.length" class="empty">Gerade läuft kein Turnier.</p>
            <div v-for="t in running" :key="t.id" class="stack gap-12">
              <TournamentTile :tournament="t" />
              <UpcomingGames v-if="t.status === 'running'" :tournament-id="t.id" />
            </div>
          </section>

          <section v-if="finished.length" class="stack gap-16">
            <SectionHeader icon="view_agenda" title="Beendete Turniere" />
            <TournamentTile v-for="t in finished" :key="t.id" :tournament="t" />
          </section>
        </div>

        <CsvImport v-if="isAdmin" />
      </div>
    </div>
  </main>
</template>

<style scoped>
.grid { display: grid; gap: 32px; grid-template-columns: 1fr; align-items: start; }
.grid.with-import { grid-template-columns: minmax(0, 1fr) minmax(0, 440px); }
.empty {
  border: 2px dashed var(--line);
  border-radius: 16px;
  padding: 24px;
  text-align: center;
}
@media screen and (max-width: 1100px) {
  .grid.with-import { grid-template-columns: 1fr; }
}
</style>
