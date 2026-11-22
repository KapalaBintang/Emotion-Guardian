# Emotion Guardian 🛡️

Emotion Guardian is an AI-powered IoT assistant designed to help users regulate anger in real-time. It actively listens to a user's voice, detects emotional escalation, and responds using a Large Language Model (OpenRouter/LangChain) with firm but supportive guidance.

## Architecture

The system is built with a decoupled event-driven architecture where AI orchestrates the logic, and deterministic rule engines govern system actions.

```text
Docker Compose
│
├── emotion_guardian_api  (FastAPI Backend, AI Pipeline)
├── postgres              (PostgreSQL Database for Memory/State)
└── mosquitto             (Eclipse Mosquitto MQTT Broker for IoT)
```

## Quick Start (Docker)

The easiest way to run the entire backend stack is using Docker Compose.

### Prerequisites
- [Docker](https://docs.docker.com/get-docker/)
- [Docker Compose](https://docs.docker.com/compose/install/)

### 1. Configuration
Copy the sample environment file for Docker:
```bash
cp backend/.env.example backend/.env.docker
```
Edit `backend/.env.docker` to include your `OPENROUTER_API_KEY` or any specific configuration.

### 2. Start the Stack
You can start the stack using the provided Makefile:
```bash
make up
```
Or directly with Docker Compose:
```bash
docker compose up -d
```

### 3. Verify
- **Backend API**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health
- **Postgres**: Available on `localhost:5432`
- **MQTT Broker**: Available on `localhost:1883`

## Local Development (Without Docker)

If you prefer to run services individually for development:

1. **Start Infrastructure**: Run Postgres and Mosquitto manually or via `docker compose up postgres mosquitto -d`.
2. **Install Dependencies**:
   ```bash
   cd backend
   uv sync
   ```
3. **Environment**: Copy `.env.example` to `.env` and set `DATABASE_URL` and `MQTT_HOST` to `localhost`.
4. **Run Backend**:
   ```bash
   uv run uvicorn main:app --reload
   ```

## Project Structure

```text
.
├── backend/
│   ├── app/          # FastAPI routes, Event pipeline, AI/Audio logic
│   ├── tests/        # Pytest test suite
│   ├── Dockerfile    # Production container for the backend
│   └── pyproject.toml# Dependency definitions
├── firmware/         # ESP32 PlatformIO project
├── mosquitto/        # Mosquitto MQTT configuration and persistent data
└── docker-compose.yml# Orchestrates the backend, db, and mqtt broker
```

## Makefile Commands

- `make up` - Start the Docker Compose stack in detached mode
- `make down` - Stop and remove the containers
- `make logs` - Tail the logs of all containers
- `make restart` - Restart all containers
- `make rebuild` - Rebuild the backend image and restart

## Documentation
- [Architecture Details](ARCHITECTURE.md)
- [Project Context](PROJECT_CONTEXT.md)
