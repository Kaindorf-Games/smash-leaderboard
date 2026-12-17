import random
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import bracket
from .bracket import BracketError, SeedInput
from .models import Match, MatchEntry, Player, Tournament


def total_rounds(t: Tournament) -> int:
    return max((m.round for m in t.matches), default=0)


def get_match(t: Tournament, round_no: int, position: int) -> Match | None:
    for m in t.matches:
        if m.round == round_no and m.position == position:
            return m
    return None


def branching(t: Tournament) -> int:
    """How many matches feed each match of the next round."""
    return t.players_per_match // t.advance_per_match


def next_match(t: Tournament, m: Match) -> Match | None:
    return get_match(t, m.round + 1, m.position // branching(t))


def feeder_matches(t: Tournament, m: Match) -> list[Match]:
    if m.round == 1:
        return []
    k = branching(t)
    return [x for x in (get_match(t, m.round - 1, m.position * k + j) for j in range(k)) if x]


def is_bye(t: Tournament, m: Match, rounds_total: int) -> bool:
    return m.round == 1 and rounds_total > 1 and len(m.entries) <= t.advance_per_match


def played_matches(t: Tournament) -> list[Match]:
    """Matches that are actually played (no byes), in play order."""
    rounds = total_rounds(t)
    return [m for m in sorted(t.matches, key=lambda m: (m.round, m.position)) if not is_bye(t, m, rounds)]


def schedule(t: Tournament) -> dict[int, tuple[int, datetime | None]]:
    """Game number and start time per match id, in play order (round by round).

    The first game starts at the tournament start, every next one an interval
    later. A game with a fixed time (time_override) starts then instead, and
    the games after it continue from there – so a break shifts everything
    that follows. Byes are not played and get no number or time.
    """
    result: dict[int, tuple[int, datetime | None]] = {}
    step = timedelta(minutes=t.match_interval)
    prev: datetime | None = None
    for i, m in enumerate(played_matches(t)):
        if m.time_override is not None:
            at = m.override_utc
        elif prev is not None:
            at = prev + step
        else:
            at = t.start_utc  # first game, or None while no start time is set
        result[m.id] = (i + 1, at)
        prev = at
    return result


def clear_bracket(db: Session, t: Tournament) -> None:
    for m in list(t.matches):
        db.delete(m)
    t.matches.clear()
    t.status = "setup"
    db.flush()


def generate(db: Session, t: Tournament, rng: random.Random | None = None) -> None:
    players = t.players
    if len(players) < 2:
        raise BracketError("Mindestens 2 Spieler werden benötigt")
    clear_bracket(db, t)

    g, a = t.players_per_match, t.advance_per_match
    groups = bracket.generate_first_round([SeedInput(p.id, p.seed) for p in players], rng, g, a)
    m = len(groups)
    rounds = bracket.round_count(len(players), g, a)
    k = g // a

    r = 1
    count = m
    while count >= 1:
        for pos in range(count):
            match = Match(round=r, position=pos, status="pending")
            t.matches.append(match)
        count //= k
        r += 1
    db.flush()

    for pos, group in enumerate(groups):
        match = get_match(t, 1, pos)
        for slot, pid in enumerate(group):
            match.entries.append(MatchEntry(player_id=pid, slot=slot))
        match.status = "ready"
    t.status = "running"
    db.flush()

    # Byes: a first-round match where everybody advances (not the final) needs no game.
    for pos in range(m):
        match = get_match(t, 1, pos)
        if is_bye(t, match, rounds):
            _apply_result(db, t, match, [e.player_id for e in match.entries])


def _apply_result(db: Session, t: Tournament, match: Match, ranking: list[int]) -> None:
    places = bracket.placement_from_ranking(ranking, [e.player_id for e in match.entries])
    for e in match.entries:
        e.placement = places[e.player_id]
    match.status = "done"

    nxt = next_match(t, match)
    if nxt is None:
        t.status = "finished"
        db.flush()
        return

    a = t.advance_per_match
    base_slot = (match.position % branching(t)) * a
    advancing = sorted(match.entries, key=lambda e: e.placement)[:a]
    for i, e in enumerate(advancing):
        nxt.entries.append(MatchEntry(player_id=e.player_id, slot=base_slot + i))
    if all(f.status == "done" for f in feeder_matches(t, nxt)):
        nxt.status = "ready"
    db.flush()


def report_result(db: Session, t: Tournament, match: Match, ranking: list[int]) -> None:
    if match.status == "pending":
        raise BracketError("Dieses Match wartet noch auf Spieler aus der vorherigen Runde")
    if match.status == "done":
        reset_result(db, t, match)
    _apply_result(db, t, match, ranking)


def reset_result(db: Session, t: Tournament, match: Match) -> None:
    if match.status != "done":
        return
    nxt = next_match(t, match)
    if nxt is not None:
        if nxt.status == "done":
            raise BracketError("Das nächste Match ist bereits gespielt. Setze zuerst dieses zurück.")
        own = {e.player_id for e in match.entries}
        for e in list(nxt.entries):
            if e.player_id in own:
                nxt.entries.remove(e)
                db.delete(e)
        nxt.status = "pending"
    for e in match.entries:
        e.placement = None
    match.status = "ready"
    t.status = "running"
    db.flush()


def open_entry(t: Tournament, player_id: int) -> MatchEntry | None:
    """The player's entry in the match they still have to play (not finished yet)."""
    for m in t.matches:
        if m.status == "done":
            continue
        for e in m.entries:
            if e.player_id == player_id:
                return e
    return None


def swap_players(db: Session, t: Tournament, player_id: int, other_id: int) -> None:
    """Swap two players between two unplayed matches of the same round."""
    if t.status != "running":
        raise BracketError("Tauschen geht nur, während das Turnier läuft")
    a, b = open_entry(t, player_id), open_entry(t, other_id)
    if a is None or b is None:
        raise BracketError("Beide Spieler müssen noch ein offenes Game haben")
    if a.match.round != b.match.round:
        raise BracketError("Getauscht werden kann nur innerhalb derselben Runde")
    if a.match_id == b.match_id:
        raise BracketError("Die Spieler sind schon im selben Game")
    # Each takes the other's slot, so the feeder groups stay intact. Remember
    # who was there before; swapping the same pair back clears the marker.
    undo = a.swapped_with_id == other_id and b.swapped_with_id == player_id
    a.player_id, b.player_id = other_id, player_id
    a.swapped_with_id, b.swapped_with_id = (None, None) if undo else (player_id, other_id)
    db.flush()


def set_seeds(db: Session, t: Tournament, player_ids: list[int]) -> None:
    ids = {p.id for p in t.players}
    if len(set(player_ids)) != len(player_ids) or not set(player_ids) <= ids:
        raise BracketError("Ungültige Spielerliste")
    order = {pid: i + 1 for i, pid in enumerate(player_ids)}
    for p in t.players:
        p.seed = order.get(p.id)
    db.flush()


def normalize_seeds(t: Tournament) -> None:
    """Make seeds contiguous 1..k, keeping their order."""
    seeded = sorted((p for p in t.players if p.seed is not None), key=lambda p: (p.seed, p.id))
    for i, p in enumerate(seeded):
        p.seed = i + 1


def standings(t: Tournament) -> list[dict]:
    rounds = total_rounds(t)
    if rounds == 0:
        return []
    last: dict[int, tuple[int, int | None]] = {}
    for m in t.matches:
        for e in m.entries:
            prev = last.get(e.player_id)
            if prev is None or m.round > prev[0]:
                last[e.player_id] = (m.round, e.placement)

    rows = [bracket.StandingInput(pid, r, pl) for pid, (r, pl) in last.items()]
    ranked = bracket.compute_standings(rows, rounds)
    return [
        {"player_id": pid, "rank": rank, "round_reached": last[pid][0], "placement": last[pid][1]}
        for pid, rank in ranked
    ]


def load_tournament(db: Session, tournament_id: int) -> Tournament | None:
    return db.scalar(select(Tournament).where(Tournament.id == tournament_id))


def player_in(t: Tournament, player_id: int) -> Player | None:
    return next((p for p in t.players if p.id == player_id), None)
