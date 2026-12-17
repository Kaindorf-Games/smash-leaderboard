from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def as_utc(dt: datetime | None) -> datetime | None:
    """Aware UTC datetime (SQLite drops the zone, so naive values are UTC)."""
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Tournament(Base):
    __tablename__ = "tournaments"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    # setup -> running -> finished
    status: Mapped[str] = mapped_column(String(20), default="setup")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    # Schedule: games start at start_time and follow every match_interval minutes.
    start_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    match_interval: Mapped[int] = mapped_column(Integer, default=10, server_default="10")
    # Format: players per match and how many of them advance (see bracket.py).
    players_per_match: Mapped[int] = mapped_column(Integer, default=4, server_default="4")
    advance_per_match: Mapped[int] = mapped_column(Integer, default=2, server_default="2")

    @property
    def start_utc(self) -> datetime | None:
        return as_utc(self.start_time)

    players: Mapped[list["Player"]] = relationship(
        back_populates="tournament", cascade="all, delete-orphan", order_by="Player.id"
    )
    matches: Mapped[list["Match"]] = relationship(
        back_populates="tournament",
        cascade="all, delete-orphan",
        order_by="[Match.round, Match.position]",
    )


class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id", ondelete="CASCADE"), index=True)
    gamertag: Mapped[str] = mapped_column(String(100))
    real_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    school_class: Mapped[str | None] = mapped_column(String(50), nullable=True)
    # 1 = best player. None = not seeded.
    seed: Mapped[int | None] = mapped_column(Integer, nullable=True)

    tournament: Mapped[Tournament] = relationship(back_populates="players")


class Match(Base):
    __tablename__ = "matches"
    __table_args__ = (UniqueConstraint("tournament_id", "round", "position"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id", ondelete="CASCADE"), index=True)
    round: Mapped[int] = mapped_column(Integer)  # 1-based
    position: Mapped[int] = mapped_column(Integer)  # 0-based within round
    # pending (waiting for players) -> ready -> done
    status: Mapped[str] = mapped_column(String(20), default="pending")
    # Fixed start time set by the admin (e.g. after a break). Later games
    # follow from here at the tournament's interval.
    time_override: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    tournament: Mapped[Tournament] = relationship(back_populates="matches")

    @property
    def override_utc(self) -> datetime | None:
        return as_utc(self.time_override)
    entries: Mapped[list["MatchEntry"]] = relationship(
        back_populates="match", cascade="all, delete-orphan", order_by="MatchEntry.slot"
    )


class MatchEntry(Base):
    __tablename__ = "match_entries"
    __table_args__ = (UniqueConstraint("match_id", "player_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), index=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"))
    slot: Mapped[int] = mapped_column(Integer)
    placement: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 1..players_per_match
    # Set when the admin swapped this player in: the player who had this spot before.
    swapped_with_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    match: Mapped[Match] = relationship(back_populates="entries")
    player: Mapped[Player] = relationship()
