.PHONY: setup dev backend frontend test build

setup:
	python3 -m venv .venv
	.venv/bin/python -m pip install -r backend/requirements-dev.txt
	cd frontend && npm install

dev:
	.venv/bin/python scripts/dev.py

backend:
	cd backend && ../.venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

frontend:
	cd frontend && npm run dev

test:
	cd backend && ../.venv/bin/python -m pytest
	cd frontend && npm run lint

build:
	cd frontend && npm run build
