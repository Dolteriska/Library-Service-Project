# Library Service Project

An online management system for a library's book borrowings, built with **Django REST Framework**. It replaces the library's paper-based tracking of books, users, and borrowings with a fully working API (no front-end — everything is done through DRF's browsable API).

## Features implemented

- **Books Service** — full CRUD for books (title, author, cover type, inventory, daily fee), with public read access and admin-only write access.
- **Users Service** — custom user model (email-based), registration, JWT authentication (obtain/refresh tokens), profile retrieval and update.
- **Borrowings Service**
  - Create a borrowing (validates book inventory, decreases inventory by 1, attaches the current user (admins can pick any user)).
  - List & detail endpoints, with filtering by `is_active` and, for admins, by `user_id`.
  - Return a borrowing (increases inventory back by 1, prevents double returns).
- **Notifications Service (Telegram)**
  - Sends a Telegram notification whenever a new borrowing is created.
  - A scheduled daily task (via Celery) checks for overdue borrowings and sends a notification for each one (or a "no borrowings overdue today" message if none are found).
- **Dockerized environment** — the whole stack (web app, PostgreSQL, Redis, Celery worker, Celery beat) runs via Docker Compose.

## Tech stack

- Python
- Django REST Framework
- PostgreSQL
- Redis
- Celery (worker + beat) for scheduled/background tasks
- Docker & Docker Compose

## Project structure (services)

```
Online_Library_Project/
├── books/         # Books Service
├── Online_Library_Project/ # main directory of the project
├── users/         # Users Service (custom user model, JWT auth)
├── borrowings/    # Borrowings Service
└── ...
```

## Getting started

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/install/) installed.
- A Telegram bot token and chat ID (needed for notifications) — see [Setting up Telegram notifications](#setting-up-telegram-notifications) below.

### 1. Clone the repository

```bash
git clone https://github.com/Dolteriska/Library-Service-Project
cd Library-Service-Project
```

### 2. Create your `.env` file

Copy the sample file and fill in your own values:

```bash
cp .env.sample .env
```

`.env.sample`:

```env
# Django
DJANGO_SECRET_KEY="YOUR_SECRET_KEY"

# Telegram
TELEGRAM_BOT_TOKEN="YOUR_TELEGRAM_BOT_TOKEN"
TELEGRAM_CHAT_ID=-111111111111

# PostgreSQL
POSTGRES_DB=library_db
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_HOST=db
POSTGRES_PORT=5432

# Redis 
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_DB=0

```
### 3. Build and run the containers

```bash
docker-compose up --build
```

The API will be available at: **http://localhost:8000/**

### 4. Create a superuser (admin)

In a separate terminal, while the containers are running (or in the same one if you run docker-compose up --build -d):

```bash
docker-compose exec web python manage.py createsuperuser
```

### 5. Stopping the containers

```bash
docker-compose down
```

To also remove the database volume (this deletes all data):

```bash
docker-compose down -v
```

## API Endpoints

### Users

| Method | Endpoint                  | Description                  |
|--------|----------------------------|-------------------------------|
| POST   | `/users/`                  | Register a new user          |
| POST   | `/users/token/`            | Obtain JWT access/refresh token |
| POST   | `/users/token/refresh/`    | Refresh JWT access token     |
| GET    | `/users/me/`                | Get current user's profile   |
| PUT/PATCH | `/users/me/`             | Update current user's profile|

### Books

| Method | Endpoint             | Description                                  |
|--------|------------------------|-----------------------------------------------|
| POST   | `/books/`              | Add a new book (admin only)                  |
| GET    | `/books/`              | List all books (public)                      |
| GET    | `/books/<id>/`         | Get book details (public)                    |
| PUT/PATCH | `/books/<id>/`      | Update a book, incl. inventory (admin only)  |
| DELETE | `/books/<id>/`         | Delete a book (admin only)                   |

### Borrowings

| Method | Endpoint                                             | Description                                     |
|--------|--------------------------------------------------------|---------------------------------------------------|
| POST   | `/borrowings/`                                         | Create a new borrowing                          |
| GET    | `/borrowings/?user_id=...&is_active=...`                | List borrowings (filter by user/active status)  |
| GET    | `/borrowings/<id>/`                                     | Get a specific borrowing                        |
| POST   | `/borrowings/<id>/return/`                              | Return a borrowed book                          |

All authentication uses **JWT** — pass the access token in the `Authorization` header as `Bearer <token>` (or your custom header name, if changed via `NextSwitchyAlpha` chrome extension).

P.S. Modheader got deleted from chrome extension shop 

## Running tests
All tests are located in borrowings/tests.py file

```bash
docker-compose exec web python manage.py test
```

Test coverage report:

```bash
docker-compose exec web coverage run manage.py test
docker-compose exec web coverage report
```

## Setting up Telegram notifications

1. Create a bot via [@BotFather](https://t.me/BotFather) on Telegram and copy the bot token.
2. Create a Telegram group/channel for notifications and add your bot to it (give him admin role).
3. Get the chat ID (e.g. by calling the bot's `getUpdates` endpoint after sending a message in the chat(visit https://api.telegram.org/bot<your_bot_api_token>/getUpdates)).
4. Add `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` to your `.env` file.

Once configured, you'll receive a Telegram message:

- Every time a new borrowing is created.
- Once a day at 9 AM by default (can change it in settings.py file by navigating CELERY_BEAT_SCHEDULE variable and changing the "schedule" key), listing all overdue borrowings (or confirming none are overdue).

## Notes

- This project is built without a front-end — all interaction happens through DRF's browsable API at `/`.
- The Payments Service (Stripe integration) is intentionally out of scope for this build.
