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
 * One text per feeder of a later-round match, e.g. ["Top 2 aus Game 3",
 * "Top 2 aus Game 4"]. Feeder j fills the slots j*advance ... (j+1)*advance-1.
 */
export function feederLabels(t: Tournament, m: Match): string[] {
  if (m.round === 1) return []
  const k = branching(t)
  return Array.from({ length: k }, (_, j) => {
    const f = findMatch(t, m.round - 1, m.position * k + j)
    return f ? `${advanceLabel(t.advance_per_match)} aus ${gameLabel(f)}` : 'offen'
  })
}

/** Feeder labels of the groups that have not arrived in this match yet. */
export function openFeeders(t: Tournament, m: Match): string[] {
  const a = t.advance_per_match
  return feederLabels(t, m).filter((_, j) => !m.entries.some((e) => Math.floor(e.slot / a) === j))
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
