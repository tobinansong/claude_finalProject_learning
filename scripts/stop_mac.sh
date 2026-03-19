#!/bin/bash

CONTAINER_NAME="finally"

if docker ps --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    docker stop "${CONTAINER_NAME}" > /dev/null
    docker rm "${CONTAINER_NAME}" > /dev/null
    echo "FinAlly stopped. Data preserved in Docker volume 'finally-data'."
elif docker ps -a --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    docker rm "${CONTAINER_NAME}" > /dev/null
    echo "Removed stopped FinAlly container. Data preserved in Docker volume 'finally-data'."
else
    echo "FinAlly is not running."
fi
