export type TournamentStatus = 'setup' | 'running' | 'finished'
export type MatchStatus = 'pending' | 'ready' | 'done'

export interface Player {
  id: number
  gamertag: string
  real_name: string | null
  school_class: string | null
  seed: number | null
}

export interface Entry {
  player_id: number
  slot: number
  placement: number | null
  /** Player who had this spot before the admin swapped them */
  swapped_with?: number | null
}

export interface Match {
  id: number
  round: number
  position: number
  status: MatchStatus
  is_bye: boolean
  /** Game number in play order; null for byes */
  number: number | null
  scheduled_at: string | null
  /** Time set by hand by the admin (later games follow from it) */
  time_fixed: boolean
  entries: Entry[]
}

export interface Round {
  round: number
  name: string
  matches: Match[]
}

export interface Standing {
  player_id: number
  rank: number | null
  round_reached: number
  placement: number | null
}

export interface TournamentSummary {
  id: number
  name: string
  status: TournamentStatus
  created_at: string
  start_time: string | null
  match_interval: number
  /** Format: players per game and how many of them advance */
  players_per_match: number
  advance_per_match: number
  player_count: number
}

export interface Tournament extends TournamentSummary {
  players: Player[]
  rounds: Round[]
  standings: Standing[]
}
