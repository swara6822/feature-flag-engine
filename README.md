# 🚀 Feature Flag & Remote Configuration Engine

A self-hosted, lightweight alternative to tools like LaunchDarkly and Firebase Remote Config. Gives developers a **centralized control plane** for their application — toggle features, update configurations, and target specific user groups in real-time, without redeploying.

---

## 📦 What It Does

- **Feature Flags** — Turn any app feature ON/OFF instantly without a new release
- **Remote Configs** — Change text, numbers, and settings at runtime
- **Real-Time Push** — WebSocket broadcasts every change instantly to all connected clients — no refresh needed
- **User Targeting** — Release features to specific groups (e.g. beta testers only)
- **Percentage Rollouts** — Gradually roll out a feature to 10%, 50%, or 100% of users using stable hash-based bucketing

---

## 🖥️ Admin Interface — Textual TUI

A clean terminal dashboard to manage everything without a browser.

```
╔══════════════════════════════════════════════════════╗
║  🚀 Feature Flag & Config Manager                    ║
╠══════════════════════════════════════════════════════╣
║  🚩 Feature Flags  |  ⚙️ Remote Configs              ║
╠══════════════════════════════════════════════════════╣
║  #  Key                 Status   Rollout  Segments   ║
║  1  dark_mode           ✅ ON    100%     Everyone   ║
║  2  new_checkout_flow   ✅ ON    50%      beta_users  ║
║  3  ai_recommendations  ❌ OFF   100%     Everyone   ║
╠══════════════════════════════════════════════════════╣
║  Space=Toggle  E=Edit  C=Create  D=Delete  Q=Quit    ║
╚══════════════════════════════════════════════════════╝
```

| Key | Action |
|---|---|
| `Space` | Toggle selected flag ON/OFF |
| `E` | Edit rollout %, target segments, or config value |
| `C` | Create a new flag or config |
| `D` | Delete selected flag or config |
| `Tab` | Switch between Flags and Configs |
| `Q` | Quit |

---

## 📱 Flutter Client — ShopNow Demo App

A mini e-commerce app that reacts to flag changes in real-time.

- Toggle `dark_mode` in TUI → app theme changes instantly
- Toggle `ai_recommendations` → AI section appears/disappears
- Edit `welcome_message` → banner updates live
- Edit `discount_percentage` → prices update with discount
- Switch between **Beta User** and **Regular User** to see different experiences based on segment targeting (Observe different feature availability based on segment targeting and rollout rules)

---

## 🚀 Getting Started

### Option 1 — Docker

```bash
git clone <repo-url>
cd feature-flag-engine
docker compose up --build
```

Backend starts at `http://localhost:8000`

### Option 2 — Local Setup

#### 1. Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn main:app --reload --port 8000
```

#### 2. Textual TUI

```bash
# New terminal, from project root
source backend/venv/bin/activate
cd dashboard
python app.py
```

#### 3. Flutter Demo App

```bash
# New terminal
cd flutter_client/example
flutter pub get
flutter run -d chrome
```

---

## 🔌 API

Interactive docs at `http://localhost:8000/docs`

Key endpoints:

```
POST   /api/v1/flags/                          Create flag
GET    /api/v1/flags/                          List all flags
POST   /api/v1/flags/{id}/toggle               Toggle ON/OFF
GET    /api/v1/flags/key/{key}/evaluate        Evaluate for a user
POST   /api/v1/configs/                        Create config
GET    /api/v1/configs/                        List all configs
POST   /api/v1/segments/{id}/users             Add user to segment
GET    /api/v1/audit-logs/                     View all audit logs
WS     /ws                                     Real-time events
```

---

## 📌 Assumptions & Additional Features

### Assumptions
- SQLite is used for simplicity — can be swapped for PostgreSQL by changing `DATABASE_URL` in `backend/app/core/config.py`
- User IDs are supplied by the calling application (authentication is out of scope)
- Rollout uses stable hash-based bucketing — `MD5(flagKey:userId) % 100` — so the same user always gets the same experience for a given rollout percentage
- `[E]` is used instead of `[Enter]` for Edit Rule — the terminal DataTable widget consumes the Enter key

### Implementation Highlights
- **Audit Logging** — every mutation is automatically logged with old/new values and timestamps, viewable via `/api/v1/audit-logs/` or Swagger UI at `/docs`
- **Clean Architecture** — domain → use cases → infrastructure → API layers for maintainability and testability
- **Create/Delete from TUI** — the PS example only showed toggle and edit; we added full create and delete directly from the terminal

---
