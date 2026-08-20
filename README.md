# SmartVision — Multi-Camera Suspicious Activity Detection System

A working implementation of the system described in the project synopsis: phone
cameras stream video to a FastAPI backend running **YOLO26** (the latest
Ultralytics release) for object detection and pose estimation, a rule engine
flags fights, weapons, intrusions into restricted zones, and abandoned
objects, and a React dashboard shows the live feeds, alerts, and analytics.
Everything runs in Docker, and every tool used is free.

```
Phone browser (camera)  ──JPEG frames over WebSocket──▶  FastAPI backend
                                                              │  YOLO26 detect + pose
                                                              │  rule engine (fight /
                                                              │  weapon / intrusion /
                                                              │  abandoned object)
                                                              │  MongoDB   (incidents)
                                                              │  SMTP      (email alerts)
                                                              ▼
                                              React dashboard (live grid, incidents,
                                              zone editor, analytics) — served + TLS
                                              terminated by Caddy
```

## 1. What's in the box

| Layer | Tool | Why it's free |
|---|---|---|
| Object detection + pose | **Ultralytics YOLO26** (nano weights) | AGPL-3.0, open weights, auto-downloaded |
| Video capture | Phone browser `getUserMedia` API | No app install, built into every phone browser |
| Backend | FastAPI + Uvicorn | MIT |
| Tracking | ByteTrack (bundled with Ultralytics) | Included |
| Database | MongoDB Community (Docker image) | Free |
| Frontend | React + Vite + Tailwind + Recharts | MIT |
| Web server / TLS | Caddy | Apache-2.0, automatic HTTPS with zero config |
| Email alerts | SMTP via a Gmail **App Password** | Free Gmail tier |
| Container orchestration | Docker + Docker Compose | Free |

No paid API keys are required anywhere in this stack.

## 2. Prerequisites

- **Docker Desktop** (Windows/Mac) or **Docker Engine + Compose plugin** (Linux) — free: https://www.docker.com/products/docker-desktop/
- A computer and a phone on the **same Wi-Fi network**
- ~6 GB free disk space (mostly for the PyTorch/Ultralytics image layer)

## 3. Setup

### 3.1 Get the project onto your machine

Unzip the project, or if you push it to GitHub first:

```bash
git clone <your-repo-url> smartvision
cd smartvision
```

### 3.2 Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and set at minimum:

- `JWT_SECRET` — generate one with `openssl rand -hex 32`
- `ADMIN_USERNAME` / `ADMIN_PASSWORD` — your dashboard login

Email alerts are optional but recommended for the "instant alerting" part of
the synopsis. To enable them with a free Gmail account:

1. Turn on 2-Step Verification on the Gmail account you'll send from.
2. Go to https://myaccount.google.com/apppasswords and create an app password.
3. In `.env`, set `SMTP_ENABLED=true`, `SMTP_USER` to that Gmail address,
   `SMTP_PASSWORD` to the 16-character app password (not your real password),
   and `ALERT_EMAIL_TO` to whoever should receive alerts.

### 3.3 Build and start everything

```bash
docker compose up --build
```

First build takes a while — it installs PyTorch/Ultralytics and downloads the
YOLO26 nano weights (detection + pose, a few MB each). Subsequent starts are
fast.

Once you see `Application startup complete` in the logs, the system is live.

### 3.4 Open the dashboard

On your computer, go to **https://\<your-computer's-LAN-IP\>:8443** (e.g.
`https://192.168.1.42:8443`). Find your LAN IP with `ipconfig` (Windows) or
`ifconfig`/`ip addr` (Mac/Linux).

Your browser will warn that the certificate isn't trusted — Caddy generates
a self-signed certificate automatically so the phone camera page has the
HTTPS context browsers require, but it isn't backed by a public certificate
authority. Click **Advanced → Proceed** (Chrome) or equivalent. This warning
is expected on every device the first time; see §7 if you'd rather have a
real trusted certificate.

Log in with the admin credentials from your `.env` file.

### 3.5 Connect a phone as a camera

1. On the dashboard, click **+ Add camera**, give it a name (e.g. "Main gate").
2. A QR code appears, pointing at `https://<lan-ip>/camera?id=...&key=...`.
3. Scan it with your phone's camera app, or manually open that link in the
   phone's browser (Chrome/Safari — same network, so the phone can reach
   your computer's IP).
4. Accept the same certificate warning, then allow camera access when
   prompted.
5. Tap **Start streaming**. The tile on the dashboard should light up
   "LIVE" within a couple of seconds, with bounding boxes drawn over
   detected people/objects.

Repeat for more phones/cameras — each gets its own camera ID and stream key,
so one phone can't accidentally push frames onto another camera's feed.

### 3.6 Draw a restricted zone (for intrusion detection)

1. Go to **Zones**, pick a camera that's currently streaming.
2. Click points on the live frame to trace a polygon (e.g. a doorway or
   platform edge), name it, and **Save zone**.
3. Any person whose position falls inside that polygon now triggers an
   `intrusion` incident (with a cooldown so it doesn't spam).

### 3.7 Try it out

- **Intrusion** — walk into the drawn zone.
- **Abandoned object** — place a backpack/bag/suitcase in frame, then step
  away for ~25 seconds (configurable via `ABANDONED_THRESHOLD_SECONDS`).
- **Weapon** — hold a knife in frame (the default `WEAPON_CLASSES` uses
  COCO's `knife` class, which YOLO26 already recognizes out of the box).
- **Fight** — two people moving their arms rapidly and close together for a
  few consecutive frames. This is a lightweight pose-velocity heuristic, not
  a trained action-recognition model — see §6 for how to upgrade it.

Each trigger creates an entry on the **Incidents** page with a snapshot, and
(if SMTP is enabled) an email with the same snapshot attached.

## 4. Project structure

```
smartvision/
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py                 FastAPI app, startup, admin seeding
│       ├── config.py                All tunables (thresholds, models, SMTP)
│       ├── database.py              MongoDB (motor) collections + indexes
│       ├── security.py              JWT auth, bcrypt password hashing
│       ├── models.py                Pydantic schemas
│       ├── detection/
│       │   ├── detector.py          YOLO26 object detection + ByteTrack
│       │   ├── pose.py               YOLO26-pose keypoints + ByteTrack
│       │   └── activity_engine.py   Fight / weapon / intrusion / abandoned-object rules
│       ├── alerts/notifier.py       SMTP email alerts
│       ├── routers/                 auth, cameras, zones, incidents, stats, stream (WS)
│       └── utils/storage.py         Snapshot saving, JPEG encode
└── frontend/
    ├── Dockerfile                    Vite build → Caddy serve
    ├── Caddyfile                     HTTPS + reverse proxy to backend
    └── src/
        ├── pages/
        │   ├── CameraCapture.jsx    The page a phone opens to stream
        │   ├── Dashboard.jsx        Live grid + add-camera QR flow
        │   ├── Incidents.jsx        Filterable incident log
        │   ├── ZoneEditor.jsx       Draw restricted zones on a live frame
        │   └── Analytics.jsx        Charts (recharts)
        └── components/               CameraTile, IncidentCard, Navbar, ...
```

## 5. How detection works (matches the synopsis pipeline)

1. **Capture** — the phone's browser grabs frames from `getUserMedia` and
   posts JPEGs over a WebSocket (~3 fps by default — plenty for these
   activity types and light on mobile data).
2. **Detect** — YOLO26 runs per-camera with its ByteTrack tracker, so every
   box carries a stable ID across frames.
3. **Analyze** — YOLO26-pose extracts keypoints per person; the fight
   heuristic looks at wrist/elbow velocity between nearby people.
4. **Decide** — `activity_engine.py` applies confidence + cooldown rules per
   event type.
5. **Alert** — a snapshot is saved, an incident is written to MongoDB, the
   dashboard is pushed a live update over its own WebSocket, and an email
   goes out if SMTP is configured.

Every camera gets its **own** detector/pose model instance (see the comment
at the top of `routers/stream.py`) — this matters because Ultralytics'
built-in tracker assumes a single continuous source when `persist=True`;
sharing one model across multiple phones would corrupt track IDs by
interleaving frames from different cameras.

## Gun detection setup

The bundled COCO model detects knives but not firearms. To enable gun alerts,
use a weapon-trained YOLO `.pt` model whose labels include one or more of
`gun`, `handgun`, `pistol`, `rifle`, or `firearm`:

1. Put the validated model file at `backend/models/gun.pt`.
2. Set `WEAPON_MODEL=/app/models/gun.pt` in `.env`.
3. Restart the deployment with `docker compose up -d --build`.

Gun detections are reported through the existing `weapon` alert, incident,
and email flow. Test the selected model against the actual camera placement
and lighting before relying on it for safety decisions.

## 6. Known limitations & how to extend them

This is a real, running pipeline, but a few pieces are intentionally simple
so the whole thing runs on a CPU for a college demo:

- **Fight detection** is a pose-velocity heuristic, not a trained model. The
  synopsis's own literature survey points at the right upgrade path:
  Carreira & Zisserman's 3D-CNN / Kinetics approach. Swap
  `activity_engine._check_fight` for a call to a trained action-recognition
  model once you have one.
- **Weapon detection** only covers COCO's `knife` class out of the box —
  YOLO26 wasn't trained on guns. For real weapon detection, fine-tune YOLO26
  on a public weapons dataset (e.g. via [Roboflow Universe](https://universe.roboflow.com),
  free tier), then point `DETECTION_MODEL` at your custom `.pt` weights.
- **Multi-camera re-identification** (tracking the same person across
  non-overlapping cameras) isn't implemented — the synopsis's own literature
  survey flags this as an open research problem. Each camera currently
  reasons independently.
- **Scale**: per-camera model instances are cheap for a handful of phones
  but won't scale to hundreds of feeds on one machine — that would need a
  shared GPU inference worker pool (e.g. Triton or a batched queue) instead.

## 7. Optional: a real trusted HTTPS certificate

The self-signed cert from §3.4 works fine for a demo but shows a browser
warning. Two free ways to get a real one:

- **Cloudflare Tunnel** (`cloudflared`, free): exposes your local Compose
  stack at a real `https://your-name.trycloudflare.com` URL with a valid
  certificate, no port forwarding or domain purchase needed. Good for a live
  evaluation/demo.
- **A real domain + Let's Encrypt**: if you deploy to a cloud VM with a
  public IP and point a domain at it, change `tls internal` to your email in
  `frontend/Caddyfile` (`tls you@example.com`) and Caddy will automatically
  issue and renew a Let's Encrypt certificate for free.

## 8. Troubleshooting

- **Camera permission popup never appears** — the page must be loaded over
  HTTPS (or `localhost`); a plain `http://` LAN IP will silently block
  `getUserMedia`. Make sure you're on `https://`.
- **Tile stays "No signal" after streaming starts** — check the backend
  logs (`docker compose logs backend`) for ingest errors, and confirm the
  phone and computer are on the same network / no client isolation is
  enabled on the Wi-Fi router.
- **Detection feels slow / low fps** — nano weights on a laptop CPU are
  usually fine for one or two cameras. For more feeds or higher accuracy,
  edit `.env` to use `yolo26s.pt`/`yolo26m.pt` and run the backend on a
  machine with an NVIDIA GPU (Ultralytics will use CUDA automatically if
  available in the container).
- **Mongo connection errors on first boot** — the backend can start slightly
  before Mongo is ready; Compose will keep it restarting until Mongo is up,
  which resolves itself within a few seconds.

## 9. Stopping / resetting

```bash
docker compose down            # stop everything, keep data
docker compose down -v         # stop and wipe Mongo + snapshot volumes
```
