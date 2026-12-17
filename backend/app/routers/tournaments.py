from datetime import timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import bracket, services
from ..auth import is_admin, require_admin
from ..bracket import BracketError
from ..config import settings
from ..csv_import import CsvImportError, parse_players
from ..db import get_db
from ..models import Match, Player, Tournament
from ..schemas import (
    EntryOut,
    LoginIn,
    MatchOut,
    MatchTimeIn,
    PlayerCreate,
    PlayerOut,
    PlayerUpdate,
    ResultIn,
    RoundOut,
    SeedsIn,
    SwapIn,
    StandingOut,
    TournamentCreate,
    TournamentDetail,
    TournamentSummary,
    TournamentUpdate,
)

router = APIRouter(prefix="/api")
admin = [Depends(require_admin)]

MAX_CSV_BYTES = 1_000_000


def _tournament(db: Session, tournament_id: int) -> Tournament:
    t = services.load_tournament(db, tournament_id)
    if t is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Turnier nicht gefunden")
    return t


def _require_setup(t: Tournament, what: str = "Spieler") -> None:
    if t.status != "setup":
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Der Turnierbaum ist schon erstellt. Setze ihn zurück, um {what} zu ändern.",
        )


def _detail(t: Tournament) -> TournamentDetail:
    rounds_total = services.total_rounds(t)
    plan = services.schedule(t)
    rounds: dict[int, list[MatchOut]] = {}
    for m in t.matches:
        number, at = plan.get(m.id, (None, None))
        rounds.setdefault(m.round, []).append(
            MatchOut(
                id=m.id,
                round=m.round,
                position=m.position,
                status=m.status,
                is_bye=services.is_bye(t, m, rounds_total),
                number=number,
                scheduled_at=at,
                time_fixed=m.time_override is not None,
                entries=[
                    EntryOut(player_id=e.player_id, slot=e.slot, placement=e.placement, swapped_with=e.swapped_with_id)
                    for e in sorted(m.entries, key=lambda e: e.slot)
                ],
            )
        )
    return TournamentDetail(
        id=t.id,
        name=t.name,
        status=t.status,
        created_at=t.created_at,
        start_time=t.start_utc,
        match_interval=t.match_interval,
        players_per_match=t.players_per_match,
        advance_per_match=t.advance_per_match,
        player_count=len(t.players),
        players=[PlayerOut.model_validate(p) for p in t.players],
        rounds=[
            RoundOut(round=r, name=bracket.round_name(r, rounds_total, services.branching(t)), matches=sorted(ms, key=lambda m: m.position))
            for r, ms in sorted(rounds.items())
        ],
        standings=[StandingOut(**s) for s in services.standings(t)],
    )


def _commit(db: Session, t: Tournament) -> TournamentDetail:
    db.commit()
    db.refresh(t)
    return _detail(t)


# --- auth -------------------------------------------------------------------


@router.post("/auth/login")
def login(body: LoginIn) -> dict:
    if not is_admin(body.password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Falsches Passwort")
    return {"ok": True}


# --- tournaments ------------------------------------------------------------


@router.get("/tournaments", response_model=list[TournamentSummary])
def list_tournaments(db: Session = Depends(get_db)):
    counts = dict(db.execute(select(Player.tournament_id, func.count()).group_by(Player.tournament_id)).all())
    ts = db.scalars(select(Tournament).order_by(Tournament.created_at.desc())).all()
    return [
        TournamentSummary(
            id=t.id,
            name=t.name,
            status=t.status,
            created_at=t.created_at,
            start_time=t.start_utc,
            match_interval=t.match_interval,
            players_per_match=t.players_per_match,
            advance_per_match=t.advance_per_match,
            player_count=counts.get(t.id, 0),
        )
        for t in ts
    ]


@router.post("/tournaments", response_model=TournamentDetail, dependencies=admin, status_code=201)
def create_tournament(body: TournamentCreate, db: Session = Depends(get_db)):
    t = Tournament(name=body.name.strip())
    db.add(t)
    return _commit(db, t)


@router.post("/tournaments/import", response_model=TournamentDetail, dependencies=admin, status_code=201)
async def import_tournament(
    name: str = Form(..., min_length=1, max_length=200),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    raw = await file.read(MAX_CSV_BYTES + 1)
    if len(raw) > MAX_CSV_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Datei ist zu groß")
    try:
        imported = parse_players(raw)
    except CsvImportError as e:
        raise HTTPException(422, str(e)) from e
    if len(imported) > settings.max_players:
        raise HTTPException(
            422,
            f"Die Datei enthält {len(imported)} Spieler, erlaubt sind höchstens {settings.max_players}.",
        )

    t = Tournament(name=name.strip())
    for p in imported:
        t.players.append(Player(gamertag=p.gamertag, real_name=p.real_name, school_class=p.school_class, seed=p.seed))
    db.add(t)
    db.flush()
    services.normalize_seeds(t)
    return _commit(db, t)


@router.get("/tournaments/{tournament_id}", response_model=TournamentDetail)
def get_tournament(tournament_id: int, db: Session = Depends(get_db)):
    return _detail(_tournament(db, tournament_id))


@router.patch("/tournaments/{tournament_id}", response_model=TournamentDetail, dependencies=admin)
def update_tournament(tournament_id: int, body: TournamentUpdate, db: Session = Depends(get_db)):
    """Rename, set the start time (null clears it), the minutes between games or the format."""
    t = _tournament(db, tournament_id)
    fields = body.model_fields_set
    if fields & {"players_per_match", "advance_per_match"}:
        g = body.players_per_match or t.players_per_match
        a = body.advance_per_match or t.advance_per_match
        if (g, a) != (t.players_per_match, t.advance_per_match):
            _require_setup(t, "das Format")
            try:
                bracket.check_format(g, a)
            except BracketError as e:
                raise HTTPException(422, str(e)) from e
            t.players_per_match, t.advance_per_match = g, a
    if "name" in fields and body.name:
        t.name = body.name.strip()
    if "start_time" in fields:
        st = body.start_time
        if st is not None and st.tzinfo is None:
            raise HTTPException(422, "Startzeit braucht eine Zeitzone (ISO-8601, z. B. 2026-12-18T09:00:00+01:00)")
        t.start_time = st.astimezone(timezone.utc) if st else None
    if "match_interval" in fields and body.match_interval:
        t.match_interval = body.match_interval
    return _commit(db, t)


@router.delete("/tournaments/{tournament_id}", dependencies=admin, status_code=204)
def delete_tournament(tournament_id: int, db: Session = Depends(get_db)):
    db.delete(_tournament(db, tournament_id))
    db.commit()


# --- players & seeding ------------------------------------------------------


@router.post("/tournaments/{tournament_id}/players", response_model=TournamentDetail, dependencies=admin)
def add_player(tournament_id: int, body: PlayerCreate, db: Session = Depends(get_db)):
    t = _tournament(db, tournament_id)
    _require_setup(t)
    if len(t.players) >= settings.max_players:
        raise HTTPException(422, f"Höchstens {settings.max_players} Spieler erlaubt")
    t.players.append(Player(gamertag=body.gamertag.strip(), real_name=body.real_name, school_class=body.school_class))
    return _commit(db, t)


@router.patch("/tournaments/{tournament_id}/players/{player_id}", response_model=TournamentDetail, dependencies=admin)
def update_player(tournament_id: int, player_id: int, body: PlayerUpdate, db: Session = Depends(get_db)):
    t = _tournament(db, tournament_id)
    p = services.player_in(t, player_id)
    if p is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Spieler nicht gefunden")
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(p, field, value.strip() if isinstance(value, str) else value)
    return _commit(db, t)


@router.delete("/tournaments/{tournament_id}/players/{player_id}", response_model=TournamentDetail, dependencies=admin)
def delete_player(tournament_id: int, player_id: int, db: Session = Depends(get_db)):
    t = _tournament(db, tournament_id)
    _require_setup(t)
    p = services.player_in(t, player_id)
    if p is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Spieler nicht gefunden")
    t.players.remove(p)
    db.flush()
    services.normalize_seeds(t)
    return _commit(db, t)


@router.put("/tournaments/{tournament_id}/seeds", response_model=TournamentDetail, dependencies=admin)
def set_seeds(tournament_id: int, body: SeedsIn, db: Session = Depends(get_db)):
    """Set the best players, best first. Players not listed become unseeded."""
    t = _tournament(db, tournament_id)
    _require_setup(t)
    try:
        services.set_seeds(db, t, body.player_ids)
    except BracketError as e:
        raise HTTPException(422, str(e)) from e
    return _commit(db, t)


# --- bracket ----------------------------------------------------------------


@router.post("/tournaments/{tournament_id}/bracket", response_model=TournamentDetail, dependencies=admin)
def generate_bracket(tournament_id: int, db: Session = Depends(get_db)):
    t = _tournament(db, tournament_id)
    try:
        services.generate(db, t)
    except BracketError as e:
        raise HTTPException(422, str(e)) from e
    return _commit(db, t)


@router.delete("/tournaments/{tournament_id}/bracket", response_model=TournamentDetail, dependencies=admin)
def reset_bracket(tournament_id: int, db: Session = Depends(get_db)):
    t = _tournament(db, tournament_id)
    services.clear_bracket(db, t)
    return _commit(db, t)


def _match(db: Session, t: Tournament, match_id: int) -> Match:
    m = next((m for m in t.matches if m.id == match_id), None)
    if m is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Match nicht gefunden")
    return m


@router.put("/tournaments/{tournament_id}/matches/{match_id}/result", response_model=TournamentDetail, dependencies=admin)
def report_result(tournament_id: int, match_id: int, body: ResultIn, db: Session = Depends(get_db)):
    t = _tournament(db, tournament_id)
    m = _match(db, t, match_id)
    try:
        services.report_result(db, t, m, body.ranking)
    except BracketError as e:
        db.rollback()
        raise HTTPException(422, str(e)) from e
    return _commit(db, t)


@router.delete("/tournaments/{tournament_id}/matches/{match_id}/result", response_model=TournamentDetail, dependencies=admin)
def reset_result(tournament_id: int, match_id: int, db: Session = Depends(get_db)):
    t = _tournament(db, tournament_id)
    m = _match(db, t, match_id)
    try:
        services.reset_result(db, t, m)
    except BracketError as e:
        raise HTTPException(status.HTTP_409_CONFLICT, str(e)) from e
    return _commit(db, t)


@router.post("/tournaments/{tournament_id}/swap", response_model=TournamentDetail, dependencies=admin)
def swap_players(tournament_id: int, body: SwapIn, db: Session = Depends(get_db)):
    """Swap two players between two unplayed games of the same round."""
    t = _tournament(db, tournament_id)
    try:
        services.swap_players(db, t, body.player_id, body.other_player_id)
    except BracketError as e:
        db.rollback()
        raise HTTPException(422, str(e)) from e
    return _commit(db, t)


@router.put("/tournaments/{tournament_id}/matches/{match_id}/time", response_model=TournamentDetail, dependencies=admin)
def set_match_time(tournament_id: int, match_id: int, body: MatchTimeIn, db: Session = Depends(get_db)):
    """Move one game to a fixed time (e.g. after a break); all later games follow.

    Send null to go back to the automatic time.
    """
    t = _tournament(db, tournament_id)
    m = _match(db, t, match_id)
    if services.is_bye(t, m, services.total_rounds(t)):
        raise HTTPException(422, "Ein Freilos hat keine Spielzeit")
    at = body.scheduled_at
    if at is not None and at.tzinfo is None:
        raise HTTPException(422, "Zeit braucht eine Zeitzone (ISO-8601, z. B. 2026-12-18T10:30:00+01:00)")
    m.time_override = at.astimezone(timezone.utc) if at else None
    return _commit(db, t)
