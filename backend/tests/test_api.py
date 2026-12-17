import os
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["ADMIN_PASSWORD"] = "secret"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

ADMIN = {"X-Admin-Token": "secret"}
SAMPLE = Path(__file__).parent / "sample_players.csv"


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def _import(client, content: bytes, name="Smash Cup"):
    return client.post(
        "/api/tournaments/import",
        data={"name": name},
        files={"file": ("players.csv", content, "text/csv")},
        headers=ADMIN,
    )


def _play_all(client, t):
    """Report every ready match (slot order = ranking) until done."""
    while t["status"] == "running":
        ready = [m for r in t["rounds"] for m in r["matches"] if m["status"] == "ready"]
        assert ready, "running tournament without ready matches"
        m = ready[0]
        ranking = [e["player_id"] for e in m["entries"]]
        res = client.put(f"/api/tournaments/{t['id']}/matches/{m['id']}/result", json={"ranking": ranking}, headers=ADMIN)
        assert res.status_code == 200, res.text
        t = res.json()
    return t


def test_requires_admin(client):
    assert client.post("/api/tournaments", json={"name": "x"}).status_code == 401
    assert client.post("/api/auth/login", json={"password": "nope"}).status_code == 401
    assert client.post("/api/auth/login", json={"password": "secret"}).status_code == 200


def test_import_sample_latin1_semicolon(client):
    res = _import(client, SAMPLE.read_bytes())
    assert res.status_code == 201, res.text
    t = res.json()
    assert t["player_count"] == 31
    tags = {p["gamertag"] for p in t["players"]}
    assert "Größenwahn" in tags and "Bürgermeister" in tags
    fox = next(p for p in t["players"] if p["gamertag"] == "Fox")
    assert fox["real_name"] == "Anna Müller" and fox["school_class"] == "1AHIF"


def test_rejects_more_than_32(client):
    csv = "player_name\n" + "\n".join(f"P{i}" for i in range(33))
    assert _import(client, csv.encode()).status_code == 422


def test_full_tournament_31(client):
    t = _import(client, SAMPLE.read_bytes()).json()
    best = [p["id"] for p in t["players"][:4]]
    t = client.put(f"/api/tournaments/{t['id']}/seeds", json={"player_ids": best}, headers=ADMIN).json()
    assert [p["seed"] for p in t["players"][:5]] == [1, 2, 3, 4, None]

    t = client.post(f"/api/tournaments/{t['id']}/bracket", headers=ADMIN).json()
    assert [len(r["matches"]) for r in t["rounds"]] == [8, 4, 2, 1]
    assert [r["name"] for r in t["rounds"]][-2:] == ["Halbfinale", "Finale"]

    # seeds are in different first-round matches
    r1 = t["rounds"][0]["matches"]
    seed_match = {e["player_id"]: m["position"] for m in r1 for e in m["entries"] if e["player_id"] in best}
    assert len(set(seed_match.values())) == 4

    # players can't be removed once the bracket exists
    pid = t["players"][-1]["id"]
    assert client.delete(f"/api/tournaments/{t['id']}/players/{pid}", headers=ADMIN).status_code == 409

    t = _play_all(client, t)
    assert t["status"] == "finished"
    ranks = sorted(s["rank"] for s in t["standings"])
    assert ranks[:4] == [1, 2, 3, 4]
    assert len(t["standings"]) == 31


def test_byes_and_reset(client):
    csv = "player_name\n" + "\n".join(f"P{i}" for i in range(9))  # 9 players -> 4 matches (3,2,2,2)
    t = _import(client, csv.encode()).json()
    t = client.post(f"/api/tournaments/{t['id']}/bracket", headers=ADMIN).json()
    r1 = t["rounds"][0]["matches"]
    assert sorted(len(m["entries"]) for m in r1) == [2, 2, 2, 3]
    assert sum(m["is_bye"] for m in r1) == 3
    assert all(m["status"] == "done" for m in r1 if m["is_bye"])

    m = next(m for m in r1 if not m["is_bye"])
    ranking = [e["player_id"] for e in m["entries"]]
    t = client.put(f"/api/tournaments/{t['id']}/matches/{m['id']}/result", json={"ranking": ranking[::-1]}, headers=ADMIN).json()
    semi = t["rounds"][1]["matches"][m["position"] // 2]
    assert semi["status"] == "ready" and len(semi["entries"]) == 4

    # bad ranking rejected
    bad = client.put(f"/api/tournaments/{t['id']}/matches/{semi['id']}/result", json={"ranking": [1, 2]}, headers=ADMIN)
    assert bad.status_code == 422

    # reset the first-round result: semi loses those players again
    t = client.delete(f"/api/tournaments/{t['id']}/matches/{m['id']}/result", headers=ADMIN).json()
    semi = t["rounds"][1]["matches"][m["position"] // 2]
    assert semi["status"] == "pending" and len(semi["entries"]) == 2

    t = _play_all(client, t)
    assert t["status"] == "finished"


def test_small_tournament_is_just_a_final(client):
    t = _import(client, b"player_name\nA\nB\nC").json()
    t = client.post(f"/api/tournaments/{t['id']}/bracket", headers=ADMIN).json()
    assert len(t["rounds"]) == 1 and t["rounds"][0]["matches"][0]["status"] == "ready"
    t = _play_all(client, t)
    assert sorted(s["rank"] for s in t["standings"]) == [1, 2, 3]


def test_schedule_every_interval(client):
    csv = "player_name\n" + "\n".join(f"P{i}" for i in range(9))  # 1 real match + 3 byes, then semis + final
    t = _import(client, csv.encode()).json()
    t = client.post(f"/api/tournaments/{t['id']}/bracket", headers=ADMIN).json()
    assert all(m["scheduled_at"] is None for r in t["rounds"] for m in r["matches"])

    t = client.patch(
        f"/api/tournaments/{t['id']}",
        json={"start_time": "2026-12-18T09:00:00+01:00", "match_interval": 10},
        headers=ADMIN,
    ).json()
    played = [m for r in t["rounds"] for m in r["matches"] if not m["is_bye"]]
    assert [m["number"] for m in played] == [1, 2, 3, 4]
    times = [m["scheduled_at"][11:16] for m in played]
    assert times == ["08:00", "08:10", "08:20", "08:30"]  # UTC
    assert all(m["number"] is None for r in t["rounds"] for m in r["matches"] if m["is_bye"])

    # naive datetimes are rejected, null clears the start time
    assert client.patch(f"/api/tournaments/{t['id']}", json={"start_time": "2026-12-18T09:00:00"}, headers=ADMIN).status_code == 422
    t = client.patch(f"/api/tournaments/{t['id']}", json={"start_time": None}, headers=ADMIN).json()
    assert t["start_time"] is None and t["match_interval"] == 10


def test_websocket_announces_changes(client):
    with client.websocket_connect("/api/ws") as ws:
        assert ws.receive_json() == {"type": "hello"}
        t = _import(client, b"player_name\nA\nB\nC").json()
        assert ws.receive_json() == {"type": "changed", "tournament_id": None}
        client.post(f"/api/tournaments/{t['id']}/bracket", headers=ADMIN)
        assert ws.receive_json() == {"type": "changed", "tournament_id": t["id"]}
        # failed requests are not announced: the next message is the pong
        client.post(f"/api/tournaments/{t['id']}/bracket")  # 401
        ws.send_text("ping")
        assert ws.receive_json() == {"type": "pong"}


def test_moving_one_game_shifts_the_following(client):
    t = _import(client, SAMPLE.read_bytes()).json()  # 31 players -> 15 games
    tid = t["id"]
    client.post(f"/api/tournaments/{tid}/bracket", headers=ADMIN)
    t = client.patch(f"/api/tournaments/{tid}", json={"start_time": "2026-12-18T08:00:00Z"}, headers=ADMIN).json()

    def times(t):
        played = sorted((m for r in t["rounds"] for m in r["matches"] if m["number"]), key=lambda m: m["number"])
        return played, [m["scheduled_at"][11:16] for m in played]

    played, before = times(t)
    assert before[:6] == ["08:00", "08:10", "08:20", "08:30", "08:40", "08:50"]

    # 30 min break before game 5: game 5 at 09:10 instead of 08:40, the rest follows
    g5 = played[4]
    t = client.put(f"/api/tournaments/{tid}/matches/{g5['id']}/time", json={"scheduled_at": "2026-12-18T09:10:00Z"}, headers=ADMIN).json()
    played, after = times(t)
    assert after[:4] == before[:4]
    assert after[4:7] == ["09:10", "09:20", "09:30"]
    assert after[-1] == "10:50"  # final moved by 30 min (was 10:20)
    assert [m["time_fixed"] for m in played].count(True) == 1

    # changing the interval keeps the fixed game where it is
    t = client.patch(f"/api/tournaments/{tid}", json={"match_interval": 5}, headers=ADMIN).json()
    _, iv = times(t)
    assert iv[:6] == ["08:00", "08:05", "08:10", "08:15", "09:10", "09:15"]
    client.patch(f"/api/tournaments/{tid}", json={"match_interval": 10}, headers=ADMIN)

    # back to automatic
    t = client.put(f"/api/tournaments/{tid}/matches/{g5['id']}/time", json={"scheduled_at": None}, headers=ADMIN).json()
    assert times(t)[1] == before

    # naive time rejected, byes rejected, admin required
    assert client.put(f"/api/tournaments/{tid}/matches/{g5['id']}/time", json={"scheduled_at": "2026-12-18T09:10:00"}, headers=ADMIN).status_code == 422
    assert client.put(f"/api/tournaments/{tid}/matches/{g5['id']}/time", json={"scheduled_at": None}).status_code == 401


def test_fixed_time_without_start_time(client):
    t = _import(client, b"player_name\n" + b"\n".join(b"P%d" % i for i in range(8))).json()  # 2 games + final
    tid = t["id"]
    t = client.post(f"/api/tournaments/{tid}/bracket", headers=ADMIN).json()
    g2 = t["rounds"][0]["matches"][1]
    t = client.put(f"/api/tournaments/{tid}/matches/{g2['id']}/time", json={"scheduled_at": "2026-12-18T12:00:00+01:00"}, headers=ADMIN).json()
    played = sorted((m for r in t["rounds"] for m in r["matches"] if m["number"]), key=lambda m: m["number"])
    assert played[0]["scheduled_at"] is None
    assert [m["scheduled_at"][11:16] for m in played[1:]] == ["11:00", "11:10"]
