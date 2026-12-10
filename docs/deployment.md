# Deployment & Local Operations

Emotion Guardian is packaged with Docker Compose for local development and single-host personal deployment.

## Docker Compose Stack (`docker-compose.yml`)

| Service | Image / Build | Default Host Binding | Purpose |
|---|---|---|---|
| `emotion_guardian_api` | `./backend/Dockerfile` | `0.0.0.0:8000` → `:8000` | FastAPI backend (runs `alembic upgrade head` then `uvicorn` via `entrypoint.sh`) |
| `postgres` | `postgres:16` | `127.0.0.1:5432` → `:5432` | Conversation memory and emotion event storage (`pg_data` volume) |
| `mosquitto` | `eclipse-mosquitto:latest` | `127.0.0.1:1883` → `:1883`, `127.0.0.1:9001` → `:9001` | Local MQTT broker (`mosquitto_data` and `mosquitto_logs` volumes) |

### Fresh-Clone Quick Start (Offline Mock Mode)

```bash
cp backend/.env.docker.example backend/.env.docker
make up
```

`backend/.env.docker.example` defaults to `LLM_PROVIDER=mock` and `AUDIO_INPUT_MODE=mock` so the entire stack starts quickly without loading `torch`/`faster-whisper` or requiring an OpenRouter API key. The default user (`DEFAULT_USER_ID`) is auto-seeded on startup.

> **Mock mode warning**: Mock mode is strictly for demos and automated tests. Switch `LLM_PROVIDER=openrouter` and set `OPENROUTER_API_KEY` in `backend/.env.docker` for real LLM responses. For live host microphone capture, run Postgres + Mosquitto in Docker and run FastAPI locally on your host (`cd backend && uv run uvicorn main:app --reload`).

---

## Exposing Mosquitto to a LAN for ESP32

By default, `docker-compose.yml` binds PostgreSQL (`127.0.0.1:5432`) and Mosquitto (`127.0.0.1:1883`, `127.0.0.1:9001`) to **localhost only** so they are not accidentally exposed on untrusted networks (e.g., coffee shop or office WiFi).

To allow a physical ESP32 on your home LAN to connect to Mosquitto:

1. Create a local override file `docker-compose.override.yml` (or bind to your specific LAN IP instead of `0.0.0.0` where possible):
   ```yaml
   services:
     mosquitto:
       ports:
         - "1883:1883"   # Exposes MQTT on LAN interfaces
   ```
2. Set `MQTT_HOST` in your gitignored `firmware/src/config/secrets.h` to your host machine's LAN IP (e.g., `192.168.1.100`).
3. Allow TCP port `1883` through your host firewall only for your local subnet.

> [!WARNING]
> **Anonymous MQTT Security Warning**: The default `mosquitto/config/mosquitto.conf` sets `allow_anonymous true` with no password or TLS for local convenience. **Never expose an anonymous MQTT broker beyond a trusted home network.**
>
> For any shared or non-private network, enable password authentication using `mosquitto_passwd`:
> 1. Generate a password file inside `mosquitto/config/passwd` (already gitignored):
>    ```bash
>    docker compose exec mosquitto mosquitto_passwd -c /mosquitto/config/passwd guardian
>    ```
> 2. Update `mosquitto/config/mosquitto.conf`:
>    ```conf
>    listener 1883
>    allow_anonymous false
>    password_file /mosquitto/config/passwd
>    ```
> 3. Set `MQTT_USERNAME` / `MQTT_PASSWORD` in both `backend/.env.docker` (or `backend/.env`) and `firmware/src/config/secrets.h`. Consider adding TLS termination if crossing untrusted networks.

---

## Local Development Without Docker for the Backend

```bash
docker compose up -d postgres mosquitto
cp backend/.env.example backend/.env
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn main:app --reload
```

## CI / CD

GitHub Actions ([.github/workflows/ci.yml](../.github/workflows/ci.yml)) runs on pushes and PRs to `main`:
1. `backend-lint-and-typecheck`: `ruff check` + non-strict `mypy`.
2. `backend-test`: `pytest` (enforcing `>= 80%` coverage) + offline heuristic eval smoke test (`evals/run_eval.py`).
3. `frontend`: `npm ci`, `npm run lint`, and `npm run build`.
4. `docker-build`: Cached Buildx image build of `backend/Dockerfile` (`push: false`).
