"""Bracket generation for free-for-all matches where the best players advance.

A tournament has a fixed format: ``g`` players per match, the top ``a`` advance
(``a`` divides ``g`` and is at most ``g / 2``). Every later match is filled by
``k = g / a`` matches of the previous round, so the bracket is a ``k``-ary tree:

    4 players, top 2 (k = 2):  32 players -> 8 matches -> 4 -> 2 -> final
    6 players, top 2 (k = 3):  32 players -> 9 matches -> 3 -> final

With ``M`` first-round matches (a power of ``k``) match ``i`` of round ``r``
feeds its top ``a`` into match ``i // k`` of round ``r + 1``, slots
``(i % k) * a ...``. The final decides places 1..g.

Fewer players are spread as evenly as possible over the first round. A match
with at most ``a`` players is a bye: everybody advances without playing.
Seeded ("best") players are spread out so they meet as late as possible.
"""

import random
from dataclasses import dataclass

PLAYERS_PER_MATCH = 4
ADVANCE_PER_MATCH = 2
MAX_PLAYERS_PER_MATCH = 8  # Smash Ultimate allows up to 8 fighters


class BracketError(ValueError):
    pass


@dataclass(frozen=True)
class SeedInput:
    player_id: int
    seed: int | None  # 1 = best; None = unseeded


def valid_formats() -> list[tuple[int, int]]:
    """All (players per match, advancing) pairs that form a clean bracket."""
    return [(g, a) for g in range(2, MAX_PLAYERS_PER_MATCH + 1) for a in range(1, g // 2 + 1) if g % a == 0]


def check_format(g: int, a: int) -> int:
    """Validate a format and return the branching factor k = g / a."""
    if (g, a) not in valid_formats():
        raise BracketError(
            f"{a} von {g} Spielern können nicht weiterkommen: Die Spieleranzahl pro Match muss durch die Anzahl "
            "der Weiterkommenden teilbar sein und höchstens die Hälfte darf weiterkommen."
        )
    return g // a


def first_round_matches(n_players: int, g: int = PLAYERS_PER_MATCH, a: int = ADVANCE_PER_MATCH) -> int:
    if n_players < 2:
        raise BracketError("Mindestens 2 Spieler werden benötigt")
    k = check_format(g, a)
    m = 1
    while m * g < n_players:
        m *= k
    return m


def round_count(n_players: int, g: int = PLAYERS_PER_MATCH, a: int = ADVANCE_PER_MATCH) -> int:
    k = g // a
    m, rounds = first_round_matches(n_players, g, a), 1
    while m > 1:
        m //= k
        rounds += 1
    return rounds


def round_name(round_no: int, total_rounds: int, branching: int = 2) -> str:
    left = total_rounds - round_no
    if left == 0:
        return "Finale"
    # Semi-/quarter-final only make sense when two matches feed each next one.
    if branching == 2 and left == 1:
        return "Halbfinale"
    if branching == 2 and left == 2:
        return "Viertelfinale"
    return f"Runde {round_no}"


def seed_positions(m: int, k: int = 2) -> list[int]:
    """Return ``pos`` where ``pos[i]`` is the match index of the (i+1)-th best seed.

    Classic bracket order, generalised to ``k`` feeders per match: seeds 1..k
    land in different top-level branches, seeds 1..k² in different branches
    one level down, and so on. Each match slot of the smaller bracket is split
    into ``k`` neighbours; the extra seeds snake back and forth so every
    branch gets a fair mix.
    """
    order = [1]
    while len(order) < m:
        n = len(order)
        order = [
            s if j == 0 else (j * n + (n + 1 - s) if j % 2 else j * n + s)
            for s in order
            for j in range(k)
        ]
    # order[i] = seed placed at match i  ->  invert
    pos = [0] * m
    for match_idx, seed in enumerate(order):
        pos[seed - 1] = match_idx
    return pos


def generate_first_round(
    players: list[SeedInput],
    rng: random.Random | None = None,
    g: int = PLAYERS_PER_MATCH,
    a: int = ADVANCE_PER_MATCH,
) -> list[list[int]]:
    """Distribute players over the first-round matches. Returns player ids per match."""
    rng = rng or random.Random()
    n = len(players)
    m = first_round_matches(n, g, a)
    positions = seed_positions(m, g // a)

    # Match capacities: as even as possible; the top seeds' matches get the
    # smaller groups (a smaller match is easier to get through).
    base, extra = divmod(n, m)
    capacity = [base] * m
    for k in range(m - extra, m):
        capacity[positions[k]] += 1

    seeded = sorted((p for p in players if p.seed is not None), key=lambda p: (p.seed, p.player_id))
    unseeded = [p for p in players if p.seed is None]

    matches: list[list[int]] = [[] for _ in range(m)]

    # Tier 1: seeds 1..m one per match. Tier 2: seeds m+1..2m snake back
    # (seed m+1 joins seed m), tier 3 forward again, ... so the best players
    # never share a group.
    tier_order = [idx for t in range(g) for idx in (positions if t % 2 == 0 else positions[::-1])]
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
    Final: places 1..g. Eliminated earlier: by round reached, then by placement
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
