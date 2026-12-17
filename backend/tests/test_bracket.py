import random

import pytest

from app.bracket import (
    BracketError,
    SeedInput,
    StandingInput,
    compute_standings,
    first_round_matches,
    generate_first_round,
    round_count,
    seed_positions,
)


@pytest.mark.parametrize(
    "n, matches, rounds",
    [(2, 1, 1), (4, 1, 1), (5, 2, 2), (8, 2, 2), (9, 4, 3), (16, 4, 3), (17, 8, 4), (32, 8, 4)],
)
def test_shape(n, matches, rounds):
    assert first_round_matches(n) == matches
    assert round_count(n) == rounds


def test_too_few_players():
    with pytest.raises(BracketError):
        first_round_matches(1)


def test_seed_positions_spread():
    pos = seed_positions(8)
    assert sorted(pos) == list(range(8))
    # seeds 1 and 2 in opposite halves
    assert (pos[0] < 4) != (pos[1] < 4)
    # seeds 1-4 in different quarters
    assert len({p // 2 for p in pos[:4]}) == 4


@pytest.mark.parametrize("n", range(2, 33))
def test_every_player_placed_once_and_groups_valid(n):
    players = [SeedInput(i, None) for i in range(n)]
    groups = generate_first_round(players, random.Random(n))
    flat = [p for g in groups for p in g]
    assert sorted(flat) == list(range(n))
    assert all(len(g) <= 4 for g in groups)
    if len(groups) > 1:
        assert all(len(g) >= 2 for g in groups)
        assert max(map(len, groups)) - min(map(len, groups)) <= 1


def test_top_seeds_in_separate_groups_and_halves():
    players = [SeedInput(i, i + 1 if i < 8 else None) for i in range(32)]
    for s in range(20):
        groups = generate_first_round(players, random.Random(s))
        where = {pid: gi for gi, g in enumerate(groups) for pid in g}
        assert len({where[i] for i in range(8)}) == 8
        assert (where[0] < 4) != (where[1] < 4)


def test_top_seeds_get_smaller_groups():
    # 30 players / 8 matches -> six groups of 4, two of 3; seeds 1+2 get the 3s
    players = [SeedInput(i, i + 1 if i < 2 else None) for i in range(30)]
    groups = generate_first_round(players, random.Random(1))
    for g in groups:
        if 0 in g or 1 in g:
            assert len(g) == 3


def test_standings_shared_ranks():
    rows = [
        StandingInput(1, 3, 1), StandingInput(2, 3, 2), StandingInput(3, 3, 3), StandingInput(4, 3, 4),
        StandingInput(5, 2, 3), StandingInput(6, 2, 3), StandingInput(7, 2, 4), StandingInput(8, 2, 4),
        StandingInput(9, 1, 3),
    ]
    ranks = dict(compute_standings(rows, 3))
    assert [ranks[i] for i in (1, 2, 3, 4)] == [1, 2, 3, 4]
    assert ranks[5] == ranks[6] == 5
    assert ranks[7] == ranks[8] == 7
    assert ranks[9] == 9


def test_standings_while_running():
    rows = [StandingInput(1, 2, None), StandingInput(2, 2, None), StandingInput(3, 1, 3)]
    ranks = dict(compute_standings(rows, 2))
    assert ranks[1] is None and ranks[2] is None
    assert ranks[3] == 3
