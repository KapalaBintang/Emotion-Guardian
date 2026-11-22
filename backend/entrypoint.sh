#!/bin/sh
set -e

# Run Alembic migrations
echo "Running database migrations..."
uv run alembic upgrade head

# Start the application
echo "Starting FastAPI server..."
exec uv run uvicorn main:app --host 0.0.0.0 --port 8000
