# Contributing to Emotion Guardian

Thank you for your interest in contributing to Emotion Guardian! Contributions of all kinds — bug fixes, tests, prompt/evaluation improvements, documentation, and hardware driver enhancements — are welcome.

## Code of Conduct

Please read and follow our [Code of Conduct](CODE_OF_CONDUCT.md) in all interactions.

## Getting Started

### Prerequisites
- Python 3.12+ and [`uv`](https://docs.astral.sh/uv/)
- Node.js 20+ (for the Next.js dashboard)
- Docker & Docker Compose (for PostgreSQL + Mosquitto)
- PlatformIO CLI (optional, only if modifying ESP32 firmware)

### Local Setup

1. **Fork and clone** the repository:
   ```bash
   git clone https://github.com/<your-username>/Emotion-Guardian.git
   cd Emotion-Guardian
   ```
2. **Backend setup**:
   ```bash
   cp backend/.env.example backend/.env
   cd backend
   uv sync
   ```
3. **Frontend setup**:
   ```bash
   cd frontend
   npm install
   ```
4. **Firmware setup** (optional):
   ```bash
   cp firmware/src/config/secrets.h.example firmware/src/config/secrets.h
   # Edit firmware/src/config/secrets.h with your local WiFi/MQTT details (never commit it)
   cd firmware
   pio run -e esp32dev
   ```

## Architectural Principles

Please keep these core design rules intact when contributing:

- **AI orchestrates, deterministic rules govern**: The LLM must never decide punishments or safety overrides. System-level blocks and hardware escalations belong in `DecisionEngine`.
- **Keep `/api/v1/interact` backward-compatible**: Preserve existing response fields so the frontend and IoT clients do not break.
- **No business logic in API routes**: Route handlers validate inputs/outputs and delegate to services (`app/services/`) and repositories (`app/repositories/`).
- **No secrets in code**: Never commit `.env*` files, API keys, WiFi passwords, or personal audio recordings.

## Development Workflow

1. Create a feature branch from `main`:
   ```bash
   git checkout -b feat/short-description
   ```
2. Follow [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`).
3. Run tests and linters before opening a PR:
   ```bash
   # Backend
   cd backend
   uv run pytest
   uv run ruff check .

   # Frontend
   cd frontend
   npm run lint
   npm run build

   # Firmware (if modified)
   cd firmware
   pio run -e esp32dev
   ```
4. Open a Pull Request using the PR template and describe how you tested your changes.

## Reporting Issues

- Use the [Bug Report](.github/ISSUE_TEMPLATE/bug_report.md) or [Feature Request](.github/ISSUE_TEMPLATE/feature_request.md) templates.
- For security vulnerabilities, **do not** open a public issue — see [SECURITY.md](SECURITY.md).
