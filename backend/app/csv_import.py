"""Parse player lists from CSV exports.

Handles the platform export format (semicolon separated, Latin-1 / Windows-1252
encoded, columns like ``player_name``, ``Name`` and ``Klasse``) as well as plain
comma separated UTF-8 files. A file without a recognisable header is read as
one player name per line.
"""

import csv
import io
from dataclasses import dataclass

GAMERTAG_COLUMNS = ["player_name", "gamertag", "tag", "nickname", "nick", "spielername", "player", "spieler", "user_name", "username"]
REAL_NAME_COLUMNS = ["name", "real_name", "realname", "full_name", "vollständiger name"]
CLASS_COLUMNS = ["klasse", "class", "school_class", "team_name", "team"]
SEED_COLUMNS = ["seed", "setzung", "rank"]


class CsvImportError(ValueError):
    pass


@dataclass
class ImportedPlayer:
    gamertag: str
    real_name: str | None = None
    school_class: str | None = None
    seed: int | None = None


def decode(raw: bytes) -> str:
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise CsvImportError("Datei-Kodierung nicht erkannt")


def _find(header: list[str], candidates: list[str]) -> int | None:
    lowered = [h.strip().lower() for h in header]
    for cand in candidates:
        if cand in lowered:
            return lowered.index(cand)
    return None


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    value = " ".join(value.split())
    return value or None


def parse_players(raw: bytes) -> list[ImportedPlayer]:
    text = decode(raw).strip()
    if not text:
        raise CsvImportError("Die Datei ist leer")

    first_line = text.splitlines()[0]
    try:
        dialect = csv.Sniffer().sniff(first_line, delimiters=";,\t|")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = ";" if ";" in first_line else ","

    rows = [r for r in csv.reader(io.StringIO(text), delimiter=delimiter) if any(c.strip() for c in r)]
    if not rows:
        raise CsvImportError("Keine Zeilen gefunden")

    header = rows[0]
    tag_idx = _find(header, GAMERTAG_COLUMNS)
    name_idx = _find(header, REAL_NAME_COLUMNS)
    class_idx = _find(header, CLASS_COLUMNS)
    seed_idx = _find(header, SEED_COLUMNS)

    if tag_idx is None and name_idx is None:
        # No known header: treat each line as one player, first column = name.
        data_rows, tag_idx, name_idx, class_idx, seed_idx = rows, 0, None, None, None
    else:
        data_rows = rows[1:]
        if tag_idx is None:
            tag_idx, name_idx = name_idx, None

    def cell(row: list[str], idx: int | None) -> str | None:
        if idx is None or idx >= len(row):
            return None
        return _clean(row[idx])

    players: list[ImportedPlayer] = []
    seen: set[str] = set()
    for row in data_rows:
        real_name = cell(row, name_idx)
        tag = cell(row, tag_idx) or real_name
        if not tag:
            continue
        # Duplicate gamertags would be impossible to tell apart in the bracket.
        base, n = tag, 2
        while tag.lower() in seen:
            tag = f"{base} ({n})"
            n += 1
        seen.add(tag.lower())

        seed = None
        seed_raw = cell(row, seed_idx)
        if seed_raw and seed_raw.isdigit() and int(seed_raw) > 0:
            seed = int(seed_raw)

        players.append(
            ImportedPlayer(
                gamertag=tag[:100],
                real_name=real_name if real_name != tag else None,
                school_class=(cell(row, class_idx) or None),
                seed=seed,
            )
        )

    if not players:
        raise CsvImportError("Keine Spieler in der Datei gefunden")
    return players
