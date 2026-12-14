.PHONY: up down logs etl etl-demo test lint format migrate

up:
	docker compose up --build -d

down:
	docker compose down

logs:
	docker compose logs -f

etl:
	docker compose --profile etl run --rm etl

etl-demo:
	docker compose --profile etl run --rm etl python -m app.pipeline.run --seed-demo

migrate:
	docker compose exec backend alembic upgrade head

test:
	pytest backend/tests frontend/tests

lint:
	ruff check backend frontend

format:
	ruff format backend frontend
