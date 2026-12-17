<script setup lang="ts">
import type { Player, Round, Standing } from '~/types'

const props = defineProps<{ standings: Standing[]; players: Map<number, Player>; rounds: Round[]; finished: boolean }>()

const roundName = (r: number) => props.rounds.find((x) => x.round === r)?.name ?? `Runde ${r}`
const podium = computed(() =>
  props.finished ? props.standings.filter((s) => s.rank != null && s.rank <= 3).sort((a, b) => a.rank! - b.rank!) : [],
)

function status(s: Standing) {
  if (s.rank == null) return { text: `Im ${roundName(s.round_reached)}`, cls: 'secondary', icon: 'sports_esports' }
  if (s.round_reached === props.rounds.length) return { text: `${s.placement}. im Finale`, cls: 'primary', icon: 'trophy' }
  return { text: `Aus im ${roundName(s.round_reached)} (${s.placement}.)`, cls: 'neutral', icon: 'block' }
}
</script>

<template>
  <div class="stack gap-32">
    <div v-if="podium.length" class="podium">
      <div v-for="s in podium" :key="s.player_id" class="step" :class="`p${s.rank}`">
        <span class="icon medal">{{ s.rank === 1 ? 'trophy' : 'military_tech' }}</span>
        <h4><PlayerLink :player="players.get(s.player_id)" /></h4>
        <p class="small">{{ players.get(s.player_id)?.real_name }}</p>
        <div class="block monospace">{{ s.rank }}</div>
      </div>
    </div>

    <KgCard padding="xs" class="table-card">
      <table class="standings">
        <thead>
          <tr>
            <th class="rank">Platz</th>
            <th>Spieler</th>
            <th class="hide-sm">Klasse</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="s in standings" :key="s.player_id" :class="{ alive: s.rank == null }">
            <td class="rank monospace">{{ s.rank ?? '–' }}</td>
            <td>
              <div class="stack">
                <span class="tag">
                  <PlayerLink :player="players.get(s.player_id)" />
                  <span v-if="players.get(s.player_id)?.seed" class="seed monospace">#{{ players.get(s.player_id)?.seed }}</span>
                </span>
                <span class="small muted">{{ players.get(s.player_id)?.real_name }}</span>
              </div>
            </td>
            <td class="hide-sm">{{ players.get(s.player_id)?.school_class ?? '–' }}</td>
            <td>
              <span class="chip" :class="status(s).cls"><span class="icon">{{ status(s).icon }}</span>{{ status(s).text }}</span>
            </td>
          </tr>
        </tbody>
      </table>
    </KgCard>
  </div>
</template>

<style scoped>
.podium {
  align-items: end;
  display: grid;
  gap: 16px;
  grid-template-areas: 'p2 p1 p3';
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin: 0 auto;
  max-width: 720px;
  width: 100%;
}
.step { align-items: center; display: flex; flex-direction: column; gap: 4px; text-align: center; }
.step h4 { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 100%; }
.p1 { grid-area: p1; } .p2 { grid-area: p2; } .p3 { grid-area: p3; }
.medal { font-size: 40px; }
.p1 .medal { color: var(--gold); font-size: 56px; }
.p2 .medal { color: var(--silver); }
.p3 .medal { color: var(--bronze); }
.block {
  align-items: center;
  border-radius: 16px 16px 0 0;
  color: #fff;
  display: flex;
  font-size: 2.5rem;
  font-weight: 600;
  justify-content: center;
  margin-top: 8px;
  width: 100%;
}
.p1 .block { background: var(--primary); height: 140px; }
.p2 .block { background: color-mix(in srgb, var(--primary) 75%, var(--surface)); height: 100px; }
.p3 .block { background: color-mix(in srgb, var(--primary) 55%, var(--surface)); height: 72px; }

.table-card { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; }
th {
  color: var(--text);
  font-size: 0.8125rem;
  font-weight: 500;
  letter-spacing: 0.08em;
  padding: 12px;
  text-align: left;
  text-transform: uppercase;
}
td { border-top: 1px solid var(--line); color: var(--heading); padding: 10px 12px; }
.rank { font-size: 1.25rem; font-weight: 600; text-align: center; width: 72px; }
tr.alive .rank { color: var(--secondary); }
.tag { font-weight: 600; }
.small { font-size: 0.8125rem; }
.seed {
  background: var(--primary-soft);
  border-radius: 6px;
  color: var(--primary);
  font-size: 0.75rem;
  margin-left: 4px;
  padding: 0 6px;
}
@media screen and (max-width: 768px) {
  .hide-sm { display: none; }
}
</style>
