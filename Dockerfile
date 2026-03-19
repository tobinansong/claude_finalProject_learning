# Stage 1: Build frontend static export
FROM node:20-slim AS frontend-build

WORKDIR /build
COPY frontend/ ./
RUN npm ci && npm run build

# Stage 2: Python backend + static frontend
FROM python:3.12-slim

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

WORKDIR /app

# Copy backend and install dependencies
COPY backend/ ./backend/
RUN cd backend && uv sync --frozen --no-dev

# Copy frontend static export
COPY --from=frontend-build /build/out ./static/

# Create db directory for SQLite volume mount
RUN mkdir -p /app/db

EXPOSE 8000

# Run uvicorn from the backend directory so the app package is importable
CMD ["uv", "run", "--no-sync", "--directory", "/app/backend", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
