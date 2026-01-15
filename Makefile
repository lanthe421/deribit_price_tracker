# Трекер цен Deribit - Команды для разработки

.PHONY: help build up down restart logs clean test lint format check install

# Цель по умолчанию
help:
	@echo "Доступные команды:"
	@echo "  make build     - Собрать Docker образы"
	@echo "  make up        - Запустить все сервисы"
	@echo "  make down      - Остановить все сервисы"
	@echo "  make restart   - Перезапустить все сервисы (с очисткой)"
	@echo "  make logs      - Показать логи всех сервисов"
	@echo "  make logs-api  - Показать логи API"
	@echo "  make logs-celery - Показать логи Celery"
	@echo "  make clean     - Очистить Docker тома и образы"
	@echo "  make test      - Запустить тесты"
	@echo "  make lint      - Запустить линтинг (flake8, mypy)"
	@echo "  make format    - Форматировать код (black)"
	@echo "  make check     - Запустить все проверки (lint + test)"
	@echo "  make install   - Установить зависимости локально"

# Docker команды
build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down

restart: down clean up
	@echo "Сервисы успешно перезапущены"

logs:
	docker-compose logs -f

logs-api:
	docker-compose logs -f app

logs-celery:
	docker-compose logs -f celery

# Команды очистки
clean:
	docker-compose down -v
	docker system prune -f
	docker volume prune -f

# Команды разработки
install:
	pip install -r requirements.txt
	pip install -e .

test:
	pytest tests/ -v

lint:
	flake8 src/ tests/
	mypy src/

format:
	black src/ tests/

check: lint test
	@echo "Все проверки пройдены!"

# Команды базы данных
db-shell:
	docker exec -it deribit-tracker-db psql -U postgres -d deribit_tracker

db-backup:
	docker exec deribit-tracker-db pg_dump -U postgres deribit_tracker > backup_$(shell date +%Y%m%d_%H%M%S).sql

# Проверки здоровья
status:
	docker-compose ps

health:
	@echo "Проверка состояния сервисов..."
	@curl -s http://localhost:8000/docs > /dev/null && echo "✅ API работает" || echo "❌ API недоступен"
	@docker exec deribit-tracker-redis redis-cli ping > /dev/null && echo "✅ Redis работает" || echo "❌ Redis недоступен"
	@docker exec deribit-tracker-db pg_isready -U postgres > /dev/null && echo "✅ PostgreSQL работает" || echo "❌ PostgreSQL недоступен"