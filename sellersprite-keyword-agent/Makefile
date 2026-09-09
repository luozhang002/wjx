.PHONY: setup dev backend frontend test build smoke-protocol

setup:
	python3 -m venv .venv
	.venv/bin/pip install -r backend/requirements-dev.txt
	cd frontend && npm install

dev:
	python3 scripts/dev.py

backend:
	cd backend && ../.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8001

frontend:
	cd frontend && npm run dev

test:
	cd backend && ../.venv/bin/pytest
	cd frontend && npm run lint
	node --check chrome-extension/service-worker.js
	node --check chrome-extension/options.js
	python3 -c 'import json; json.load(open("chrome-extension/manifest.json", encoding="utf-8"))'

build:
	cd frontend && npm run build

smoke-protocol:
	cd backend && PYTHONPATH=. ../.venv/bin/python scripts/dynamic_tool_smoke.py
