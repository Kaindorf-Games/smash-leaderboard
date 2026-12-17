"""Tournament formats other than 4 players / top 2."""

import os
import random

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("ADMIN_PASSWORD", "secret")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import bracket  # noqa: E402
from app.bracket import SeedInput  # noqa: E402
from app.config import settings  # noqa: E402
from app.main import app  # noqa: E402

ADMIN = {"X-Admin-Token": settings.admin_password}


def test_valid_formats():
    formats = bracket.valid_formats()
    assert (4, 2) in formats and (2, 1) in formats and (6, 3) in formats and (8, 2) in formats
    assert (4, 3) not in formats  # 3 of 4 would never shrink the field
    assert (5, 2) not in formats  # 2 doesn't divide 5
    with pytest.raises(bracket.BracketError):
        bracket.check_format(4, 3)


@pytest.mark.parametrize(
    ("n", "g", "a", "matches", "rounds"),
    [
        (32, 4, 2, 8, 4),
        (32, 2, 1, 16, 5),  # classic 1-vs-1 knockout
        (32, 6, 2, 9, 3),   # 9 -> 3 -> final
        (32, 6, 3, 8, 4),
        (32, 8, 2, 4, 2),   # 4 full groups of 8 -> final
        (32, 8, 4, 4, 3),
        (32, 8, 1, 8, 2),   # 8 groups, winners meet in an 8-player final
        (8, 8, 2, 1, 1),
        (9, 3, 1, 3, 2),
    ],
)
def test_shapes(n, g, a, matches, rounds):
    assert bracket.first_round_matches(n, g, a) == matches
    assert bracket.round_count(n, g, a) == rounds


def test_seed_positions_spread_over_branches():
    # 9 matches, 3 feeders each: seeds 1-3 in different thirds, 1-9 all apart.
    pos = bracket.seed_positions(9, 3)
    assert sorted(pos) == list(range(9))
    assert len({p // 3 for p in pos[:3]}) == 3
    assert bracket.seed_positions(8, 2) == bracket.seed_positions(8)


def test_seeds_spread_in_first_round():
    players = [SeedInput(i, i if i <= 9 else None) for i in range(1, 33)]
    groups = bracket.generate_first_round(players, random.Random(1), 6, 2)
    assert len(groups) == 9
    assert sorted(len(g) for g in groups) == [3, 3, 3, 3, 4, 4, 4, 4, 4]
    for g in groups:
        assert len([p for p in g if p <= 9]) == 1


def test_round_names():
    assert bracket.round_name(2, 3, 2) == "Halbfinale"
    assert bracket.round_name(2, 3, 3) == "Runde 2"
    assert bracket.round_name(3, 3, 3) == "Finale"


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def _tournament(client, n, g, a):
    t = client.post("/api/tournaments", json={"name": f"{g}/{a} mit {n}"}, headers=ADMIN).json()
    for i in range(n):
        client.post(f"/api/tournaments/{t['id']}/players", json={"gamertag": f"P{i + 1}"}, headers=ADMIN)
    res = client.patch(
        f"/api/tournaments/{t['id']}", json={"players_per_match": g, "advance_per_match": a}, headers=ADMIN
    )
    assert res.status_code == 200, res.text
    return res.json()


def _play_all(client, t):
    while t["status"] == "running":
        m = next(m for r in t["rounds"] for m in r["matches"] if m["status"] == "ready")
        ranking = [e["player_id"] for e in m["entries"]]
        res = client.put(f"/api/tournaments/{t['id']}/matches/{m['id']}/result", json={"ranking": ranking}, headers=ADMIN)
        assert res.status_code == 200, res.text
        t = res.json()
    return t


@pytest.mark.parametrize(("g", "a"), bracket.valid_formats())
def test_every_format_plays_through(client, g, a):
    for n in (2, g, g + 1, 17, 32):
        t = _tournament(client, n, g, a)
        assert (t["players_per_match"], t["advance_per_match"]) == (g, a)
        t = client.post(f"/api/tournaments/{t['id']}/bracket", headers=ADMIN).json()

        rounds = t["rounds"]
        assert len(rounds) == bracket.round_count(n, g, a)
        for r in rounds:
            for m in r["matches"]:
                assert len(m["entries"]) <= g
                assert m["is_bye"] == (r["round"] == 1 and len(rounds) > 1 and len(m["entries"]) <= a)
        # Every match after round 1 receives exactly g players over the tournament.
        t = _play_all(client, t)
        assert t["status"] == "finished"
        for r in t["rounds"][1:]:
            for m in r["matches"]:
                assert len(m["entries"]) == min(g, n), (n, r["round"], m)
        final = t["rounds"][-1]["matches"][0]
        assert sorted(e["placement"] for e in final["entries"]) == list(range(1, len(final["entries"]) + 1))
        ranks = [s["rank"] for s in t["standings"]]
        assert None not in ranks and len(ranks) == n and min(ranks) == 1


def test_later_round_waits_for_all_feeders(client):
    t = _tournament(client, 32, 6, 2)  # 9 -> 3 -> final, 3 feeders per match
    t = client.post(f"/api/tournaments/{t['id']}/bracket", headers=ADMIN).json()
    r1 = t["rounds"][0]["matches"]
    for m in r1[:2]:
        t = client.put(
            f"/api/tournaments/{t['id']}/matches/{m['id']}/result",
            json={"ranking": [e["player_id"] for e in m["entries"]]},
            headers=ADMIN,
        ).json()
    nxt = t["rounds"][1]["matches"][0]
    assert nxt["status"] == "pending" and sorted(e["slot"] for e in nxt["entries"]) == [0, 1, 2, 3]
    m = r1[2]
    t = client.put(
        f"/api/tournaments/{t['id']}/matches/{m['id']}/result",
        json={"ranking": [e["player_id"] for e in m["entries"]]},
        headers=ADMIN,
    ).json()
    nxt = t["rounds"][1]["matches"][0]
    assert nxt["status"] == "ready" and len(nxt["entries"]) == 6


def test_format_validation_and_lock(client):
    t = _tournament(client, 8, 4, 2)
    url = f"/api/tournaments/{t['id']}"
    assert client.patch(url, json={"advance_per_match": 3}, headers=ADMIN).status_code == 422
    assert client.patch(url, json={"players_per_match": 9}, headers=ADMIN).status_code == 422
    assert client.patch(url, json={"players_per_match": 6, "advance_per_match": 3}).status_code == 401
    client.post(f"{url}/bracket", headers=ADMIN)
    res = client.patch(url, json={"players_per_match": 2, "advance_per_match": 1}, headers=ADMIN)
    assert res.status_code == 409
    # Sending the unchanged format (e.g. together with a rename) is fine.
    assert client.patch(url, json={"name": "X", "players_per_match": 4}, headers=ADMIN).status_code == 200


def _entries(t, round_no):
    return {m["id"]: m for m in t["rounds"][round_no - 1]["matches"]}


def _swap(client, t, a, b):
    return client.post(f"/api/tournaments/{t['id']}/swap", json={"player_id": a, "other_player_id": b}, headers=ADMIN)


def test_swap_players_in_same_round(client):
    t = _tournament(client, 16, 4, 2)
    t = client.post(f"/api/tournaments/{t['id']}/bracket", headers=ADMIN).json()
    m1, m2, m3 = t["rounds"][0]["matches"][:3]
    a, b = m1["entries"][0], m2["entries"][3]

    res = _swap(client, t, a["player_id"], b["player_id"])
    assert res.status_code == 200, res.text
    t = res.json()
    r1 = _entries(t, 1)
    # Each player takes over the other's slot.
    assert {"player_id": b["player_id"], "slot": a["slot"], "placement": None, "swapped_with": a["player_id"]} in r1[
        m1["id"]
    ]["entries"]
    assert {"player_id": a["player_id"], "slot": b["slot"], "placement": None, "swapped_with": b["player_id"]} in r1[
        m2["id"]
    ]["entries"]
    others = [e for e in r1[m1["id"]]["entries"] if e["player_id"] != b["player_id"]]
    assert all(e["swapped_with"] is None for e in others)

    # Swapping the same pair back removes the marker.
    t = _swap(client, t, a["player_id"], b["player_id"]).json()
    r1 = _entries(t, 1)
    assert all(e["swapped_with"] is None for m in r1.values() for e in m["entries"])
    t = _swap(client, t, a["player_id"], b["player_id"]).json()

    # Same game, missing auth, unknown player.
    assert _swap(client, t, m1["entries"][1]["player_id"], m1["entries"][2]["player_id"]).status_code == 422
    assert client.post(f"/api/tournaments/{t['id']}/swap", json={"player_id": 1, "other_player_id": 2}).status_code == 401
    assert _swap(client, t, a["player_id"], 999999).status_code == 422

    # A finished game is locked: its players can't be swapped any more.
    t = client.put(
        f"/api/tournaments/{t['id']}/matches/{m3['id']}/result",
        json={"ranking": [e["player_id"] for e in m3["entries"]]},
        headers=ADMIN,
    ).json()
    loser = next(e["player_id"] for e in _entries(t, 1)[m3["id"]]["entries"] if e["placement"] == 4)
    assert _swap(client, t, a["player_id"], loser).status_code == 422

    # The winners of game 3 wait in round 2 and can't swap with round-1 players.
    winner = next(e["player_id"] for e in _entries(t, 1)[m3["id"]]["entries"] if e["placement"] == 1)
    res = _swap(client, t, winner, a["player_id"])
    assert res.status_code == 422 and "Runde" in res.json()["detail"]


def test_swap_needs_running_tournament(client):
    t = _tournament(client, 8, 4, 2)
    ids = [p["id"] for p in t["players"]]
    assert _swap(client, t, ids[0], ids[1]).status_code == 422
