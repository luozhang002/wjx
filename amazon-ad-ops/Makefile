PYTHON ?= python3.12

.PHONY: setup dev backend frontend test lint build check infra-up infra-down

setup:
	$(PYTHON) -m venv .venv
	.venv/bin/pip install -r backend/requirements-dev.txt
	cd frontend && npm install

dev:
	$(PYTHON) scripts/dev.py

backend:
	cd backend && ../.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8002

frontend:
	cd frontend && npm run dev

test:
	cd backend && ../.venv/bin/pytest

lint:
	cd backend && ../.venv/bin/ruff check .
	cd frontend && npm run lint

build:
	cd frontend && npm run build

check: test lint build

infra-up:
	docker compose up -d postgres redis

infra-down:
	docker compose down
