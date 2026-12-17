# Kaindorf Games – Smash Turnier-Leaderboard

Turnierbaum und Rangliste für Super Smash Bros. Ultimate.
Bis zu 32 Spieler, 4 Spieler pro Match, die besten 2 kommen weiter.

- **Backend:** FastAPI + SQLAlchemy + PostgreSQL (`backend/`)
- **Frontend:** Nuxt 4 im Design der Kaindorf-Games-Plattform, Hell/Dunkel (`frontend/`)

## Starten (Docker)

```bash
cp .env.example .env   # ADMIN_PASSWORD setzen!
docker compose up -d --build
```

Dann <http://localhost:3000> öffnen → **Admin-Login** → CSV hochladen.

## Ablauf

1. **CSV hochladen** (Übersicht). Erkannt werden die Spalten `player_name` (Gamertag), `Name`, `Klasse`
   – also direkt der Export der Turnier-Plattform (`;`-getrennt, Windows-1252/UTF-8).
   Alternativ: eine Datei mit einem Namen pro Zeile. Optional: Spalte `seed`.
2. **Topspieler setzen** (Tab *Spieler*): Stern anklicken, Reihenfolge mit den Pfeilen ändern.
   Gesetzte Spieler kommen in verschiedene Matches und Bracket-Hälften (Setzliste #1 und #2 erst im Finale),
   die Top-Seeds bekommen bei ungerader Spielerzahl die kleineren Gruppen.
3. **Turnierbaum erstellen.** Übrige Spieler werden zufällig verteilt.
4. **Ergebnisse eintragen:** Im Match auf *Ergebnis eintragen*, Spieler in Reihenfolge der Platzierung anklicken.
   Platz 1+2 rücken automatisch weiter. Ergebnisse lassen sich ändern/löschen, solange das nächste Match noch nicht gespielt ist.
5. **Zeitplan** (Tab *Spielplan*, Admin): Turnierbeginn und Minuten pro Game (Standard 10) festlegen.
   Jedes Game bekommt eine Uhrzeit (Freilose werden übersprungen). Die Übersicht zeigt die nächsten Games.
6. **Rangliste** zeigt Live-Platzierungen und am Ende das Podest.
7. **Spieler-Details:** Klick auf einen Namen (Turnierbaum, Spielplan, Rangliste, Spielerliste) öffnet einen Dialog
   mit Klasse, Setzplatz, Platzierung, nächstem Game und allen bisherigen Games.
8. **Vollbild** (für alle, z. B. Beamer): gespiegelter Turnierbaum mit Finale in der Mitte, automatisch skaliert,
   Uhr und „Als Nächstes“-Anzeige. Wechselt alle 20 s zwischen Turnierbaum, Spielplan und Rangliste (abschaltbar).
   `Esc` beendet den Vollbildmodus.

### Live-Updates

Jede Änderung des Admins wird per WebSocket (`/api/ws`) an alle offenen Seiten gemeldet, die dann neu laden –
ohne manuelles Aktualisieren. Fällt die Verbindung aus, verbindet sich die Seite selbst neu und fragt bis dahin
alle 15 s ab. Status siehe unten links in der Sidebar.

Im Docker-Setup nimmt ein nginx (`proxy/nginx.conf`) Port 3000 entgegen und leitet `/api` inkl. WebSocket
ans Backend, alles andere an Nuxt. Das Backend muss mit **einem** Worker laufen (Standard), da die
WebSocket-Verbindungen im Prozess gehalten werden.

### Turnierform

| Spieler | Runden                                      |
|---------|---------------------------------------------|
| 2–4     | Finale                                       |
| 5–8     | 2 Matches → Finale                           |
| 9–16    | 4 Matches → Halbfinale → Finale              |
| 17–32   | 8 Matches → Viertelfinale → Halbfinale → Finale |

Spieler werden gleichmäßig verteilt (Gruppen von 3–4). Matches mit nur 2 Spielern sind Freilose.
Ausgeschiedene teilen sich Plätze nach Runde und Platzierung (z. B. beide Dritten im Halbfinale = Platz 5).

## Entwicklung

```bash
# Datenbank
docker compose up -d db
# (Port freigeben: in docker-compose.yml bei db "ports: ['5432:5432']" ergänzen)

# Backend
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt pytest httpx
ADMIN_PASSWORD=admin .venv/bin/uvicorn app.main:app --reload
.venv/bin/python -m pytest            # Tests (SQLite, kein Postgres nötig)

# Frontend (leitet /api/** an NUXT_API_URL weiter, Standard http://localhost:8000)
cd frontend
npm install
npm run dev
```

API-Dokumentation: <http://localhost:8000/docs> (bzw. Backend-Container).
Admin-Endpunkte erwarten den Header `X-Admin-Token: <ADMIN_PASSWORD>`.

Hinweis: Die Tabellen werden beim Start automatisch angelegt (`create_all`), neue Spalten ergänzt `ensure_columns`
in `backend/app/db.py`. Bei größeren Schemaänderungen besser Alembic einführen.

Uhrzeiten werden in der Zeitzone `Europe/Vienna` angezeigt und eingegeben (`frontend/app/utils/format.ts`).
