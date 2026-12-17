<script setup lang="ts">
import type { Player } from '~/types'

const props = defineProps<{ player: Player | undefined }>()
const tournamentId = inject(TOURNAMENT_ID, null)
const { open } = usePlayerDialog()
// Player details are for admins only; everyone else just sees the name.
const { isAdmin } = useAdmin()

function show() {
  if (props.player && tournamentId != null) open(tournamentId, props.player.id)
}
</script>

<template>
  <span v-if="!isAdmin" class="ellipsis plain"><slot>{{ player?.gamertag ?? '?' }}</slot></span>
  <button
    v-else
    type="button"
    class="player-link ellipsis"
    :title="player?.real_name ? `${player.real_name} – Details anzeigen` : 'Details anzeigen'"
    @click.stop="show"
  >
    <slot>{{ player?.gamertag ?? '?' }}</slot>
  </button>
</template>

<style scoped>
.plain { display: inline-block; max-width: 100%; vertical-align: bottom; }
.player-link {
  background: none;
  border: none;
  color: inherit;
  cursor: pointer;
  font: inherit;
  font-weight: inherit;
  max-width: 100%;
  padding: 0;
  text-align: left;
}
.player-link:hover, .player-link:focus-visible {
  color: var(--primary);
  outline: none;
  text-decoration: underline;
  text-underline-offset: 3px;
}
</style>
