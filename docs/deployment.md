# Deployment & Environment

Emotion Guardian is currently designed for local development, with paths clear for production containerization.

## Environment Variables (`.env`)

The system relies on a `.env` file at the root. (See `.env.example`).

```ini
# OpenRouter (LLM)
OPENROUTER_API_KEY=your_key_here

# Whisper Configuration
WHISPER_MODEL_SIZE=base

# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/emotion_guardian

# Logging
LOG_LEVEL=INFO
```

## Local Development (uv)

This project strictly uses `uv` for ultra-fast dependency resolution and virtual environments.

1. **Install dependencies**:
   ```bash
   uv sync
   ```
2. **Run Migrations**:
   ```bash
   alembic upgrade head
   ```
3. **Run the server**:
   ```bash
   uvicorn main:app --reload
   ```

## Docker Containerization (Planned)

While not fully implemented in the current Sprint, production deployments will use Docker.

### Proposed `docker-compose.yml`

```yaml
version: '3.8'
services:
  api:
    build: .
    ports:
      - "8000:8000"
    env_file:
      - .env
    depends_on:
      - db
      - mqtt

  db:
    image: postgres:15
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: emotion_guardian
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data

  mqtt:
    image: eclipse-mosquitto:latest
    ports:
      - "1883:1883"

volumes:
  pgdata:
```

## CI/CD 

Current testing is performed locally via `pytest`. The system enforces an 80% coverage threshold.

```bash
python -m pytest tests/unit/ -v
```

Future CI/CD pipelines (e.g., GitHub Actions) should run:
1. `black` and `ruff` formatting checks.
2. `pytest` suite ensuring >80% coverage.
3. Docker image build and push.
