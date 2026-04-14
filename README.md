# Digital Signage

Self-hosted digital signage for Raspberry Pi.

- **Master** — one Pi running the CMS (React web UI) + SQLite content store + sync API. Also plays content on its own attached screen.
- **Slaves** — any number of Pis running a fullscreen `mpv` player that pulls playlists and media from the master.
- **Offline-first** — every slave caches media by sha256 and keeps playing when the network goes down.
- **Content** — JPEG, PNG, WebP images, MP4 video.

## Repo layout

```
master/        FastAPI + SQLite CMS and sync server
slave/         Player + sync agent (uses mpv)
web/           React + Vite admin UI (served by master in production)
scripts/       Install scripts and systemd units
shared/        Protocol notes
```

## Dev setup (on a laptop)

```bash
# Backend
cd master
python3 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
python -m app.main               # http://localhost:8000

# Frontend (new terminal)
cd web
npm install
npm run dev                      # http://localhost:5173 (proxies /api to :8000)

# Slave (new terminal — mpv optional in dev, falls back to logging)
cd slave
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
# create a device in the UI, copy its pairing code, then:
SIGNAGE_MASTER_URL=http://localhost:8000 SIGNAGE_PAIRING_CODE=ABC123 python -m agent.main
```

## Docker deployment (recommended)

**Master** (any host with Docker):
```bash
docker compose up -d master
# UI + API on http://<host>:8000
```

**Slave player** on a Raspberry Pi (hardware-accelerated mpv via `/dev/dri`):
```bash
# 1. In the master UI, Devices → Add device → copy the pairing code
# 2. On the slave Pi:
export SIGNAGE_MASTER_URL=http://<master-ip>:8000
export SIGNAGE_PAIRING_CODE=ABC123
docker compose --profile player up -d slave
```

On the master Pi itself you can also run the local player the same way
(`SIGNAGE_MASTER_URL=http://localhost:8000`) — the master appears as just
another device in the dashboard.

Standalone image builds:
```bash
docker build -f master/Dockerfile -t signage-master .
docker build -f slave/Dockerfile  -t signage-slave  .
```

## Bare-metal install (alternative)

**Master Pi** (does everything + plays content):
```bash
sudo ./scripts/install-master.sh
```

**Slave Pi**:
```bash
sudo ./scripts/install-slave.sh http://<master-ip>:8000 <pairing-code>
```

Pairing codes are generated in the web UI under **Devices → Add device**.

## How it works

1. Admin uploads media (stored on disk keyed by sha256) and builds a playlist in the web UI.
2. Admin creates a "device" entry per screen → UI shows a pairing code.
3. The slave (or the master's local player) uses the pairing code once to obtain a long-lived bearer token.
4. Every `SIGNAGE_POLL_INTERVAL_S` seconds the slave `GET`s `/api/sync/manifest?since=<etag>`.
   - If the etag hasn't changed, the server returns 304 and the slave does nothing.
   - If it has changed, the slave downloads any missing media by sha256, verifies checksums, and atomically swaps its active playlist — so it never plays a half-downloaded file.
5. The slave sends a heartbeat so the dashboard shows it as online.
6. When the network is down, the slave keeps playing the last fully-synced playlist indefinitely.

## Next milestones

- **M4** — offline hardening: resumable downloads, reboot smoke tests.
- **M5** — schedules (time-of-day / day-of-week playlist rules).
- **M6** — installer polish, kiosk autostart, tested on fresh Pi OS images.
- **M7** — optional cloud relay for masters behind NAT.
