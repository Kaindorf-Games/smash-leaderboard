<script setup lang="ts">
import type { Player } from '~/types'

// Marks a player the admin swapped into this game: "⇄ <who had the spot before>".
defineProps<{ partner: Player | undefined }>()
</script>

<template>
  <span v-if="partner" class="swap-badge" :title="`Getauscht mit ${partner.gamertag}`">
    <span class="icon">swap_horiz</span>
    <span class="ellipsis">{{ partner.gamertag }}</span>
  </span>
</template>

<style scoped>
.swap-badge {
  align-items: center;
  background: color-mix(in srgb, var(--warning) 16%, transparent);
  border-radius: 6px;
  color: var(--warning);
  display: inline-flex;
  flex-shrink: 1;
  font-size: 0.75rem;
  font-weight: 600;
  gap: 2px;
  max-width: 110px;
  min-width: 0;
  padding: 0 6px 0 2px;
  white-space: nowrap;
}
.icon { flex-shrink: 0; font-size: 16px; }
.ellipsis { overflow: hidden; text-overflow: ellipsis; }
</style>
