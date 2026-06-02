#!/bin/bash
set -e

# Check .env exists
if [ ! -f .env ]; then
    echo "Warning: .env file not found. Copying from .env.example..."
    cp .env.example .env
    echo "Please edit .env with your API keys before running."
    exit 1
fi

if [ "$1" = "--docker" ]; then
    echo "Starting with Docker..."
    docker compose up --build
else
    echo "Starting in development mode..."
    echo "Backend: http://localhost:8000"
    echo "Frontend: cd frontend && npm run dev"

    # Install backend dependencies if needed
    pip install -r requirements.txt -q 2>/dev/null

    uvicorn api.main:app --reload --port 8000
fi
