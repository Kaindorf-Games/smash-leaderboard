<script setup lang="ts">
import type { TournamentSummary } from '~/types'

const props = defineProps<{ tournament: TournamentSummary }>()
const phase = computed(() => props.tournament.status)
</script>

<template>
  <NuxtLink :to="`/tournament/${tournament.id}`" class="tile" :class="phase">
    <div class="row gap-16">
      <div class="thumb"><span class="icon">sports_esports</span></div>
      <div class="stack gap-4 grow">
        <h6 class="ellipsis">{{ tournament.name }}</h6>
        <div class="row gap-8 wrap">
          <span class="chip" :class="statusChip[tournament.status]">{{ statusLabel[tournament.status] }}</span>
          <span class="chip neutral"><span class="icon">group</span>{{ tournament.player_count }} Spieler</span>
          <span class="chip neutral"><span class="icon">sports_esports</span>{{ tournament.players_per_match }}er · {{ advanceLabel(tournament.advance_per_match) }}</span>
          <span v-if="tournament.start_time" class="chip neutral"><span class="icon">schedule</span>Start {{ formatDateTime(tournament.start_time) }}</span>
          <span v-else class="chip neutral"><span class="icon">event</span>{{ formatDate(tournament.created_at) }}</span>
        </div>
      </div>
      <span class="icon arrow">chevron_right</span>
    </div>
  </NuxtLink>
</template>

<style scoped>
.tile {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  box-shadow: var(--shadow);
  color: inherit;
  display: block;
  padding: 16px;
  transition: 0.25s;
}
.tile.running {
  background: linear-gradient(color-mix(in srgb, var(--secondary) 15%, transparent), transparent 68.75%) var(--surface);
  outline: 2px solid var(--secondary);
}
.tile.setup {
  background: linear-gradient(color-mix(in srgb, var(--warning) 15%, transparent), transparent 68.75%) var(--surface);
}
.tile:hover { transform: translateY(-2px); }
.thumb {
  align-items: center;
  background: var(--surface-sunken);
  border: 2px solid var(--primary-ring);
  border-radius: 8px;
  color: var(--primary);
  display: flex;
  flex-shrink: 0;
  height: 56px;
  justify-content: center;
  width: 56px;
}
.arrow { color: var(--text); }
</style>
