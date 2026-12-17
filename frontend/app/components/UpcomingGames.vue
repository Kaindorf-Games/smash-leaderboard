<script setup lang="ts">
import type { Player, Tournament } from '~/types'

// Next games of one tournament, for the overview page.
const props = defineProps<{ tournamentId: number }>()
provide(TOURNAMENT_ID, props.tournamentId)

const { data: tournament, refresh } = await useFetch<Tournament>(`/api/tournaments/${props.tournamentId}`, {
  key: `tournament-${props.tournamentId}`,
})
const players = computed(() => new Map<number, Player>((tournament.value?.players ?? []).map((p) => [p.id, p])))

useLive((e) => {
  if (e === 'all' || e === props.tournamentId) refresh()
})
</script>

<template>
  <div v-if="tournament && tournament.rounds.length && tournament.status === 'running'" class="stack gap-8">
    <p class="small label">Nächste Games</p>
    <ScheduleList :tournament="tournament" :players="players" upcoming-only :limit="4" />
    <PlayerDialog :tournament="tournament" :players="players" @update="tournament = $event" />
  </div>
</template>

<style scoped>
.label { font-weight: 500; letter-spacing: 0.08em; text-transform: uppercase; }
</style>
