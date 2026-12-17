import type { Match, Tournament } from '~/types'

/** All games that are actually played (no byes), in play order. */
export function games(t: Tournament): Match[] {
  return t.rounds
    .flatMap((r) => r.matches)
    .filter((m) => m.number != null)
    .sort((a, b) => a.number! - b.number!)
}

export function roundName(t: Tournament, round: number): string {
  return t.rounds.find((r) => r.round === round)?.name ?? `Runde ${round}`
}

export function findMatch(t: Tournament, round: number, position: number): Match | undefined {
  return t.rounds.find((r) => r.round === round)?.matches.find((m) => m.position === position)
}

export function gameLabel(m: Match): string {
  return m.number != null ? `Game ${m.number}` : 'Freilos'
}

/**
 * Text for the two open halves of a later-round match, e.g.
 * ["Top 2 aus Game 3", "Top 2 aus Game 4"]. Slots 0-1 come from the
 * first feeder, slots 2-3 from the second.
 */
export function feederLabels(t: Tournament, m: Match): [string, string] {
  if (m.round === 1) return ['', '']
  const label = (pos: number) => {
    const f = findMatch(t, m.round - 1, pos)
    return f ? `Top 2 aus ${gameLabel(f)}` : 'offen'
  }
  return [label(m.position * 2), label(m.position * 2 + 1)]
}

/** Games that are playable now (all players known, no result yet). */
export function readyGames(t: Tournament): Match[] {
  return games(t).filter((m) => m.status === 'ready')
}

export function upcomingGames(t: Tournament): Match[] {
  return games(t).filter((m) => m.status !== 'done')
}

export function matchesOf(t: Tournament, playerId: number): Match[] {
  return t.rounds.flatMap((r) => r.matches).filter((m) => m.entries.some((e) => e.player_id === playerId))
}
