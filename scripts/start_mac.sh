#!/bin/bash
set -e

IMAGE_NAME="finally"
CONTAINER_NAME="finally"
VOLUME_NAME="finally-data"
PORT=8000

# Check if container is already running
if docker ps --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    echo "FinAlly is already running at http://localhost:${PORT}"
    exit 0
fi

# Remove stopped container with same name if it exists
if docker ps -a --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    docker rm "${CONTAINER_NAME}" > /dev/null
fi

# Build image if it doesn't exist or if --build flag is passed
if [ "$1" = "--build" ] || ! docker image inspect "${IMAGE_NAME}" > /dev/null 2>&1; then
    echo "Building FinAlly Docker image..."
    docker build -t "${IMAGE_NAME}" "$(dirname "$0")/.."
fi

# Find .env file (look in script dir's parent = project root)
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ENV_FILE="${PROJECT_ROOT}/.env"

ENV_FLAG=""
if [ -f "${ENV_FILE}" ]; then
    ENV_FLAG="--env-file ${ENV_FILE}"
fi

# Run the container
docker run -d \
    --name "${CONTAINER_NAME}" \
    -v "${VOLUME_NAME}:/app/db" \
    -p "${PORT}:8000" \
    ${ENV_FLAG} \
    "${IMAGE_NAME}"

echo "FinAlly is running at http://localhost:${PORT}"
