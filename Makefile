.PHONY: up down logs restart rebuild

up:
	@test -f backend/.env.docker || cp backend/.env.docker.example backend/.env.docker
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f

restart:
	docker compose restart

rebuild:
	@test -f backend/.env.docker || cp backend/.env.docker.example backend/.env.docker
	docker compose up -d --build
