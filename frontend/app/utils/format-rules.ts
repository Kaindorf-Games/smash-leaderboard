// Tournament format: `size` players per game, the best `advance` go on.
// Mirrors backend/app/bracket.py.

interface Format {
  players_per_match: number
  advance_per_match: number
}

export const MAX_PLAYERS_PER_MATCH = 8

/** Valid "advance" values for a game size: divides it, at most half of it. */
export function advanceOptions(size: number): number[] {
  return Array.from({ length: Math.floor(size / 2) }, (_, i) => i + 1).filter((a) => size % a === 0)
}

/** How many games feed each game of the next round. */
export function branching(f: Format): number {
  return f.players_per_match / f.advance_per_match
}

export function advanceLabel(a: number): string {
  return a === 1 ? 'Sieger' : `Top ${a}`
}

/** e.g. "4 Spieler pro Game · Top 2 weiter" */
export function formatLabel(f: Format): string {
  return `${f.players_per_match} Spieler pro Game · ${advanceLabel(f.advance_per_match)} weiter`
}

/** Games per round for n players, e.g. [8, 4, 2, 1]. */
export function bracketShape(n: number, size: number, advance: number): number[] {
  if (n < 2) return []
  const k = size / advance
  let m = 1
  while (m * size < n) m *= k
  const rounds = [m]
  while (m > 1) rounds.push((m /= k))
  return rounds
}
