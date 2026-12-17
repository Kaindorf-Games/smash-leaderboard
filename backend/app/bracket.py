"""Bracket generation for 4-player free-for-all matches where the top 2 advance.

Shape: with ``M`` first-round matches (a power of two) the bracket has
``log2(M) + 1`` rounds. Match ``i`` of round ``r`` feeds its top two into match
``i // 2`` of round ``r + 1``, so every later match has exactly 4 players and
the final decides places 1-4.

    32 players -> 8 matches -> 4 -> 2 -> final

Fewer players are spread as evenly as possible over the first round, so a
match never has fewer than 2 players (2-player matches are byes: both advance).
Seeded ("best") players are spread out so they meet as late as possible.
"""

import math
import random
from dataclasses import dataclass

PLAYERS_PER_MATCH = 4
ADVANCE_PER_MATCH = 2


class BracketError(ValueError):
    pass


@dataclass(frozen=True)
class SeedInput:
    player_id: int
    seed: int | None  # 1 = best; None = unseeded


def first_round_matches(n_players: int) -> int:
    if n_players < 2:
        raise BracketError("Mindestens 2 Spieler werden benötigt")
    m = 1
    while m * PLAYERS_PER_MATCH < n_players:
        m *= 2
    return m


def round_count(n_players: int) -> int:
    return int(math.log2(first_round_matches(n_players))) + 1


def round_name(round_no: int, total_rounds: int) -> str:
    left = total_rounds - round_no
    if left == 0:
        return "Finale"
    if left == 1:
        return "Halbfinale"
    if left == 2:
        return "Viertelfinale"
    return f"Runde {round_no}"


def seed_positions(m: int) -> list[int]:
    """Return ``pos`` where ``pos[k]`` is the match index of the k-th best seed.

    Classic bracket order: seed 1 and 2 land in opposite halves, seeds 1-4 in
    different quarters, and so on.
    """
    order = [1]
    while len(order) < m:
        size = len(order) * 2
        order = [x for s in order for x in (s, size + 1 - s)]
    # order[i] = seed placed at match i  ->  invert
    pos = [0] * m
    for match_idx, seed in enumerate(order):
        pos[seed - 1] = match_idx
    return pos


def generate_first_round(players: list[SeedInput], rng: random.Random | None = None) -> list[list[int]]:
    """Distribute players over the first-round matches. Returns player ids per match."""
    rng = rng or random.Random()
    n = len(players)
    m = first_round_matches(n)
    positions = seed_positions(m)

    # Match capacities: as even as possible; the top seeds' matches get the
    # smaller groups (a 3-player match is easier to get through).
    base, extra = divmod(n, m)
    capacity = [base] * m
    for k in range(m - extra, m):
        capacity[positions[k]] += 1

    seeded = sorted((p for p in players if p.seed is not None), key=lambda p: (p.seed, p.player_id))
    unseeded = [p for p in players if p.seed is None]

    matches: list[list[int]] = [[] for _ in range(m)]

    # Tier 1: seeds 1..m one per match. Tier 2: seeds m+1..2m snake back
    # (seed m+1 joins seed m), so the best players never share a group.
    tier_order = positions + positions[::-1]
    overflow: list[SeedInput] = []
    for i, p in enumerate(seeded):
        if i < len(tier_order) and len(matches[tier_order[i]]) < capacity[tier_order[i]]:
            matches[tier_order[i]].append(p.player_id)
        else:
            overflow.append(p)

    rest = overflow + unseeded
    rng.shuffle(rest)
    free = [idx for idx in range(m) for _ in range(capacity[idx] - len(matches[idx]))]
    rng.shuffle(free)
    for p, idx in zip(rest, free, strict=True):
        matches[idx].append(p.player_id)

    return matches


def placement_from_ranking(ranking: list[int], entries: list[int]) -> dict[int, int]:
    """Validate an ordered result (best first) for a match and map player -> place."""
    if sorted(ranking) != sorted(entries):
        raise BracketError("Die Platzierung muss genau alle Spieler des Matches enthalten")
    return {pid: i + 1 for i, pid in enumerate(ranking)}


@dataclass
class StandingInput:
    player_id: int
    exit_round: int  # last round the player took part in
    placement: int | None  # placement in that match (None = still playing)


def compute_standings(rows: list[StandingInput], total_rounds: int) -> list[tuple[int, int | None]]:
    """Rank players. Returns (player_id, rank) with shared ranks for ties.

    Players still in the tournament get rank ``None`` and are listed first.
    Final: places 1-4. Eliminated earlier: by round reached, then by placement
    in the elimination match (3rd before 4th); equal ones share a rank.
    """
    alive = [r for r in rows if r.placement is None]
    done = [r for r in rows if r.placement is not None]
    done.sort(key=lambda r: (-r.exit_round, r.placement))

    result: list[tuple[int, int | None]] = [(r.player_id, None) for r in alive]
    # Everyone still playing will finish ahead of everyone already out.
    offset = len(alive)
    rank = 0
    prev: tuple[int, int] | None = None
    for i, r in enumerate(done):
        key = (r.exit_round, r.placement)
        # Final placements are unique ranks; earlier rounds share by placement.
        if r.exit_round == total_rounds or key != prev:
            rank = offset + i + 1
        prev = key
        result.append((r.player_id, rank))
    return result
