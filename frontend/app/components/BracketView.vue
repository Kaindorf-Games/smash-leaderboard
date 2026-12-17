<script setup lang="ts">
import type { Match, Player, Round, Tournament } from '~/types'

const props = defineProps<{
  tournament: Tournament
  players: Map<number, Player>
  editable: boolean
  /** Spectator/beamer mode: no scrolling, mirrored bracket with the final in the middle */
  fit?: boolean
}>()
const emit = defineEmits<{ edit: [Match] }>()
const hovered = ref<number | null>(null)

const rounds = computed(() => props.tournament.rounds)
const last = computed(() => rounds.value.length)
const nextGame = computed(() => readyGames(props.tournament)[0]?.id)

interface Column {
  key: string
  round: Round
  matches: Match[]
  /** where lines come in from / go out to */
  inFrom: ('left' | 'right')[]
  outTo: 'left' | 'right' | null
  /** consecutive matches that feed the same next match (joined by a vertical line) */
  group: number
}

const k = computed(() => branching(props.tournament))

const columns = computed<Column[]>(() => {
  const rs = rounds.value
  const R = rs.length
  // Mirroring needs every round to split into two equal sides, i.e. an even
  // number of feeders per match (2 for 4 players / top 2).
  if (!props.fit || R < 2 || k.value % 2) {
    return rs.map((r) => ({
      key: `${r.round}`,
      round: r,
      matches: r.matches,
      inFrom: r.round > 1 ? ['left'] : [],
      outTo: r.round < R ? 'right' : null,
      group: k.value,
    }))
  }
  // Mirrored: first half of every round on the left, second half on the right.
  const left: Column[] = []
  const right: Column[] = []
  for (const r of rs.slice(0, -1)) {
    const half = r.matches.length / 2
    // The round before the final feeds it from both sides: half a group each.
    const group = r.round === R - 1 ? k.value / 2 : k.value
    const inFrom = r.round > 1 ? ['left' as const] : []
    left.push({ key: `l${r.round}`, round: r, matches: r.matches.slice(0, half), inFrom, outTo: 'right', group })
    right.unshift({
      key: `r${r.round}`,
      round: r,
      matches: r.matches.slice(half),
      inFrom: r.round > 1 ? ['right'] : [],
      outTo: 'left',
      group,
    })
  }
  const final = rs[R - 1]!
  return [
    ...left,
    { key: 'final', round: final, matches: final.matches, inFrom: ['left', 'right'], outTo: null, group: 1 },
    ...right,
  ]
})

/** Where a slot sits in its feeder group: the vertical joiner runs from first to last. */
function joinClass(c: Column, index: number) {
  if (!c.outTo || c.group < 2) return ''
  const i = index % c.group
  return i === 0 ? 'join-first' : i === c.group - 1 ? 'join-last' : 'join-mid'
}
</script>

<template>
  <div class="scroller" :class="{ fit }">
    <div class="bracket">
      <div
        v-for="c in columns"
        :key="c.key"
        class="col"
        :class="{
          'in-left': c.inFrom.includes('left'),
          'in-right': c.inFrom.includes('right'),
          'out-left': c.outTo === 'left',
          'out-right': c.outTo === 'right',
          center: c.key === 'final' && fit,
        }"
      >
        <div class="round-head">
          <h6>{{ c.round.name }}</h6>
          <p class="small">{{ c.round.matches.length }} {{ c.round.matches.length === 1 ? 'Match' : 'Matches' }}</p>
        </div>
        <div class="matches">
          <div v-for="(m, i) in c.matches" :key="m.id" class="slot" :class="joinClass(c, i)">
            <span v-if="c.inFrom.includes('left')" class="in in-l" />
            <span v-if="c.inFrom.includes('right')" class="in in-r" />
            <MatchCard
              v-model:hovered="hovered"
              :match="m"
              :players="players"
              :feeders="feederLabels(tournament, m)"
              :highlight="fit && m.id === nextGame"
              :is-final="c.round.round === last"
              :size="tournament.players_per_match"
              :advance="tournament.advance_per_match"
              :editable="editable"
              @edit="emit('edit', $event)"
            />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Padding keeps the 2px outline of active matches inside the scroll box,
   otherwise overflow clips it on the first column. */
.scroller {
  overflow-x: auto;
  padding: 6px 6px 16px;
}
.scroller.fit { overflow: visible; padding-bottom: 6px; }
.bracket {
  display: flex;
  min-width: max-content;
}
.col {
  display: flex;
  flex-direction: column;
}
.round-head { padding-bottom: 16px; }
.center .round-head { text-align: center; }
.matches {
  display: flex;
  flex: 1;
  flex-direction: column;
}
/* Each slot takes an equal share of the column height, so a match in the
   next round sits exactly in the middle of its feeders. */
.slot {
  align-items: center;
  display: flex;
  flex: 1;
  padding: 10px 0;
  position: relative;
}
.col.in-left .slot, .col.out-left .slot, .col.in-left .round-head, .col.out-left .round-head { padding-left: 32px; }
.col.in-right .slot, .col.out-right .slot, .col.in-right .round-head, .col.out-right .round-head { padding-right: 32px; }

/* line out of a match */
.col.out-right .slot::after, .col.out-left .slot::after {
  border-top: 2px solid var(--line);
  content: '';
  position: absolute;
  top: 50%;
  width: 32px;
}
.col.out-right .slot::after { right: 0; }
.col.out-left .slot::after { left: 0; }

/* vertical joiner through the feeder matches of one next-round match */
.slot[class*='join-']::before {
  content: '';
  position: absolute;
}
.col.out-right .slot[class*='join-']::before { border-right: 2px solid var(--line); right: 0; }
.col.out-left .slot[class*='join-']::before { border-left: 2px solid var(--line); left: 0; }
.slot.join-first::before { bottom: 0; top: 50%; }
.slot.join-mid::before { bottom: 0; top: 0; }
.slot.join-last::before { bottom: 50%; top: 0; }

/* line into a match */
.in {
  border-top: 2px solid var(--line);
  position: absolute;
  top: 50%;
  width: 32px;
}
.in-l { left: 0; }
.in-r { right: 0; }
</style>
