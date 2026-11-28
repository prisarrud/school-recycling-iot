.PHONY: up logs down

up:
	docker compose up --build --wait

logs:
	docker compose logs --follow

down:
	docker compose down
