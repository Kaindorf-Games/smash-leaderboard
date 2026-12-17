# Kaindorf Games – Smash Turnier-Leaderboard

Turnierbaum und Rangliste für Super Smash Bros. Ultimate.
Bis zu 32 Spieler, 4 Spieler pro Match, die besten 2 kommen weiter.

- **Backend:** FastAPI + SQLAlchemy + PostgreSQL (`backend/`)
- **Frontend:** Nuxt 4 im Design der Kaindorf-Games-Plattform, Hell/Dunkel (`frontend/`)

## Starten (Docker)

Die ganze App steckt in **einem Image** (`Dockerfile`): FastAPI liefert API, WebSocket und das
fertig gebaute Nuxt-Frontend auf Port 8000 aus. Nur PostgreSQL läuft als eigener Container.

Passwörter liegen als **Docker-Secrets** in einzelnen Dateien in `secrets/` (nicht im Git):

```bash
mkdir -p secrets && chmod 700 secrets
openssl rand -base64 18 | tr -d '\n' > secrets/admin_password      # Admin-Login
openssl rand -base64 18 | tr -d '\n' > secrets/postgres_password   # Datenbank
chmod 644 secrets/*   # der App-Container läuft als Nicht-root (UID 10001) und muss sie lesen können

docker compose up -d          # Image aus der Registry (ghcr.io) – oder:
docker compose up -d --build  # lokal bauen
```

Dann <http://localhost:3000> öffnen → **Admin-Login** (Passwort aus `secrets/admin_password`) → CSV hochladen.

Die App läuft fest auf Port 3000. Eine bestimmte Image-Version statt `latest`: `TAG=1.0.0 docker compose up -d`.

**Wichtig:** `secrets/postgres_password` wird nur beim allerersten Start der Datenbank übernommen.
Später ändern: zuerst in Postgres (`ALTER USER smash PASSWORD '…'`), dann die Datei.

### Konfiguration der App

Jede Einstellung geht als Umgebungsvariable oder als Datei über `<NAME>_FILE`
(beides gleichzeitig ist ein Fehler):

| Variable                                    | Bedeutung                                                   |
|---------------------------------------------|-------------------------------------------------------------|
| `ADMIN_PASSWORD` / `ADMIN_PASSWORD_FILE`    | Admin-Passwort                                              |
| `DATABASE_URL`                              | z. B. `postgresql+psycopg://smash@db:5432/smash`            |
| `DATABASE_PASSWORD` / `DATABASE_PASSWORD_FILE` | Passwort, wird in `DATABASE_URL` eingesetzt              |
| `FRONTEND_DIR`                              | gebautes Frontend (im Image `/app/static`)                  |

## CI/CD (GitHub Actions)

`.github/workflows/release.yml` läuft, sobald ein **Tag `v*`** gepusht wird:

1. Backend-Tests (`pytest`) und Frontend-Typecheck,
2. danach Build des Images und Push nach `ghcr.io/kaindorf-games/smash-leaderboard`
   mit den Tags `1.2.0`, `1.2` und `latest` (Vorabversionen wie `v1.3.0-rc.1` bekommen kein `latest`).

Release erstellen:

```bash
git tag v1.0.0
git push origin v1.0.0
```

Fortschritt unter *Actions* im GitHub-Repo. Das Image bekommt den Login über den eingebauten `GITHUB_TOKEN`,
es sind keine Repo-Secrets nötig. Ist das Paket privat, auf dem Server einmal
`docker login ghcr.io` (mit einem Personal Access Token mit `read:packages`) ausführen.

Auf dem Server aktualisieren:

```bash
docker compose pull && docker compose up -d   # bzw. TAG=1.0.0 davor für eine feste Version
```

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

API, WebSocket und Frontend laufen über denselben Port. Hinter einem eigenen Reverse-Proxy (z. B. für HTTPS)
muss `/api/ws` WebSocket-Upgrades durchlassen. Die App muss mit **einem** Worker laufen (Standard), da die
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
npm run typecheck
```

Das Frontend ist eine Single-Page-App (`ssr: false`), `npm run generate` erzeugt die statischen Dateien
in `.output/public`, die das Backend mit `FRONTEND_DIR` ausliefert.

API-Dokumentation: <http://localhost:8000/docs> (im Docker-Setup <http://localhost:3000/docs>).
Admin-Endpunkte erwarten den Header `X-Admin-Token: <ADMIN_PASSWORD>`.

Hinweis: Die Tabellen werden beim Start automatisch angelegt (`create_all`), neue Spalten ergänzt `ensure_columns`
in `backend/app/db.py`. Bei größeren Schemaänderungen besser Alembic einführen.

Uhrzeiten werden in der Zeitzone `Europe/Vienna` angezeigt und eingegeben (`frontend/app/utils/format.ts`).
