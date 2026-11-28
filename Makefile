.PHONY: up logs down evaluate

up:
	docker compose up --build --wait

logs:
	docker compose logs --follow

down:
	docker compose down

evaluate:
	@docker compose --progress quiet run --build --quiet-build --no-deps --rm -T dashboard python evaluate.py
