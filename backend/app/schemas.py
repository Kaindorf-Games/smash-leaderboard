from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PlayerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    gamertag: str
    real_name: str | None
    school_class: str | None
    seed: int | None


class PlayerCreate(BaseModel):
    gamertag: str = Field(min_length=1, max_length=100)
    real_name: str | None = Field(default=None, max_length=200)
    school_class: str | None = Field(default=None, max_length=50)


class PlayerUpdate(BaseModel):
    gamertag: str | None = Field(default=None, min_length=1, max_length=100)
    real_name: str | None = Field(default=None, max_length=200)
    school_class: str | None = Field(default=None, max_length=50)


class EntryOut(BaseModel):
    player_id: int
    slot: int
    placement: int | None
    swapped_with: int | None = Field(default=None, description="Player who had this spot before an admin swap")


class MatchOut(BaseModel):
    id: int
    round: int
    position: int
    status: str
    is_bye: bool
    number: int | None = Field(description="Game number in play order; None for byes")
    scheduled_at: datetime | None
    time_fixed: bool = Field(description="True if the admin set this game's time by hand")
    entries: list[EntryOut]


class RoundOut(BaseModel):
    round: int
    name: str
    matches: list[MatchOut]


class StandingOut(BaseModel):
    player_id: int
    rank: int | None
    round_reached: int
    placement: int | None


class TournamentSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    status: str
    created_at: datetime
    start_time: datetime | None = None
    match_interval: int = 10
    players_per_match: int = 4
    advance_per_match: int = 2
    player_count: int = 0


class TournamentDetail(TournamentSummary):
    players: list[PlayerOut]
    rounds: list[RoundOut]
    standings: list[StandingOut]


class TournamentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class TournamentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    start_time: datetime | None = None  # send null to clear
    match_interval: int | None = Field(default=None, ge=1, le=180)
    # Format, only while the bracket is not generated (see bracket.valid_formats)
    players_per_match: int | None = Field(default=None, ge=2, le=8)
    advance_per_match: int | None = Field(default=None, ge=1, le=4)


class MatchTimeIn(BaseModel):
    scheduled_at: datetime | None = Field(description="New start time (with zone); null = back to automatic")


class SeedsIn(BaseModel):
    player_ids: list[int]


class SwapIn(BaseModel):
    player_id: int
    other_player_id: int = Field(description="Player in another unplayed game of the same round")


class ResultIn(BaseModel):
    ranking: list[int] = Field(description="Player ids, best first")


class LoginIn(BaseModel):
    password: str
