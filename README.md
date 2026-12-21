# Foodgram

Веб-приложение «Фудграм»: пользователи публикуют рецепты, добавляют чужие
рецепты в избранное, подписываются на авторов и формируют список покупок.

## Адрес проекта

Проект развёрнут на виртуальном сервере и доступен по адресу:

- https://meylikh.chickenkiller.com
- IP сервера: 51.250.67.207

Спецификация API доступна по адресу:
https://meylikh.chickenkiller.com/api/docs/

Админ-панель Django:
https://meylikh.chickenkiller.com/admin/

Данные администратора для проверки указаны в файле `tests.yml`.

## Тестовые пользователи

- Администратор: `admin@foodgram.ru` / `FoodgramAdmin2026!`
- Пользователь: `anna@foodgram.ru` / `AnnaChef2026!`
- Пользователь: `ivan@foodgram.ru` / `IvanCook2026!`

## Стек

- Python 3.12, Django 4.2, Django REST Framework, Djoser
- PostgreSQL 13.10
- React (готовый SPA-фронтенд из папки `frontend`)
- Gunicorn, Nginx, Docker, Docker Compose
- CI/CD: GitHub Actions (тесты, сборка образов, публикация на Docker Hub,
  автоматический деплой на сервер)

## Локальный запуск

Из папки `infra`:

```bash
docker compose up --build
```

После сборки фронтенда и запуска контейнеров приложение доступно по адресу
http://localhost, документация API — http://localhost/api/docs/.

При необходимости наполнить базу тестовыми данными:

```bash
docker compose exec backend python manage.py load_ingredients
docker compose exec backend python manage.py seed_test_data
```

## Переменные окружения

Для production-развёртывания в каталоге `~/foodgram` на сервере используется
файл `.env`:

```
POSTGRES_DB=foodgram
POSTGRES_USER=foodgram_user
POSTGRES_PASSWORD=<пароль>
DB_HOST=db
DB_PORT=5432
SECRET_KEY=<секретный ключ>
DEBUG=False
ALLOWED_HOSTS=meylikh.chickenkiller.com,51.250.67.207,localhost,127.0.0.1
CSRF_TRUSTED_ORIGINS=https://meylikh.chickenkiller.com
```

## CI/CD

Workflow `.github/workflows/main.yml` при пуше в ветку `main`:

1. запускает flake8 и тесты Django с PostgreSQL;
2. собирает и пушит образы `foodgram_backend`, `foodgram_frontend`,
   `foodgram_gateway` в Docker Hub;
3. копирует `docker-compose.production.yml` на сервер и обновляет контейнеры,
   выполняет миграции, сбор статики и загрузку тестовых данных.

## Структура проекта

- `backend/` — Django-проект (приложения `users` и `recipes`)
- `frontend/` — SPA-фронтенд
- `infra/` — конфигурация Nginx, локальный `docker-compose.yml` и Dockerfile
  gateway-контейнера
- `docker-compose.production.yml` — production-конфигурация для сервера
- `docs/` — OpenAPI-спецификация и страница ReDoc
- `data/` — исходный список ингредиентов
