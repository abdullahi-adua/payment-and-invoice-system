# Payment and Invoice System

A Django REST Framework API for managing clients, creating invoices with line items, and processing payments securely through Paystack. Includes automated PDF invoice generation and email delivery via Celery.

## Live Demo

## Live Demo

**[Explore the Live API on Swagger](https://payment-and-invoice-system.onrender.com/api/docs/)**

## Features

- **JWT Authentication** — register, login, and refresh tokens
- **Client Management** — user-owned clients with unique email validation
- **Invoice Management** — invoices with nested line items, created in a single request
- **Auto-Generated Invoice Numbers** — unique identifiers assigned automatically
- **Paystack Integration** — initialize payments via Paystack's hosted checkout
- **Secure Webhook Processing** — HMAC-SHA512 signature verification and idempotency (prevents double-charging)
- **Automated PDF Generation** — HTML-to-PDF invoices generated via Celery
- **Email Delivery** — invoices emailed to clients automatically via Celery
- **Financial Data Protection** — `PROTECT` on all critical relations (no accidental deletion)
- **Cross-User Security** — users can only access their own clients, invoices, and payments
- **Rate Limiting** — throttling on auth endpoints to prevent brute-force attacks
- **Automated Tests** — 8 Pytest tests covering core business logic, security, and webhooks
- **CI/CD Pipeline** — GitHub Actions runs tests on every push
- **Swagger/OpenAPI Docs** — interactive API explorer at `/api/docs/`

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.12 |
| Framework | Django 6.1, Django REST Framework 3.18 |
| Database | PostgreSQL 16 |
| Cache / Broker | Redis 7 |
| Background Tasks | Celery 5.7 |
| Authentication | djangorestframework-simplejwt |
| Payment Provider | Paystack |
| PDF Generation | xhtml2pdf |
| API Docs | drf-spectacular (OpenAPI 3) |
| Config | django-environ |
| Containerization | Docker + Docker Compose |
| Testing | Pytest + pytest-django + factory_boy + pytest-mock |
| CI/CD | GitHub Actions |

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) or Docker Engine
- [Git](https://git-scm.com/)
- A [Paystack](https://paystack.com) account (test mode is free)

## Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/abdullahi-adua/payment-and-invoice-system
cd payment-and-invoice-system
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Update the values in `.env`:

- `SECRET_KEY` — generate one with command below
- `DEBUG` — usually `True` for local development
- `ALLOWED_HOSTS` — comma-separated hostnames, for example `localhost,127.0.0.1,web`
- `POSTGRES_PASSWORD` — strong database password
- `PAYSTACK_SECRET_KEY` — your Paystack test secret key (sk_test_...), available in your Paystack dashboard under Settings → API Keys & Webhooks


Generate a Django secret key:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 3. Start the app

```bash
docker compose up --build -d
```

Wait a few moments for PostgreSQL to become ready, then run database migrations:

```bash
docker compose exec web python manage.py migrate
```

Create an admin account if needed:

```bash
docker compose exec web python manage.py createsuperuser
```

### 4. Access the API

| Service | URL |
|---|---|
| API root | http://localhost:8000/api/ |
| Swagger UI | http://localhost:8000/api/docs/ |
| OpenAPI schema | http://localhost:8000/api/schema/ |
| Django admin | http://localhost:8000/admin/ |

## API Endpoints

### Authentication
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/auth/register/` | Register a new user |
| `POST` | `/api/auth/login/` | Obtain JWT access and refresh tokens |
| `POST` | `/api/auth/refresh/` | Refresh an access token |

### Clients
| Method | Path | Description |
|---|---|---|
| `GET` / `POST` | `/api/client/` | List or create client |
| `GET` / `PUT` / `PATCH` / `DELETE` | `/api/client/{id}/` | Retrieve, update, or delete a client |

### Invoices
| Method | Path | Description |
|---|---|---|
| `GET` / `POST` | `/api/invoice/` | List or create invoices |
| `GET` / `PUT` / `PATCH` / `DELETE` | `/api/invoice/{id}/` | Retrieve, update, or delete an invoice |
| `POST`| `/api/invoice/{id}/pay/` | Initialize a Paystack payment for an invoice |

### Line Items
| Method | Path | Description |
|---|---|---|
| `GET` / `POST` | `/api/lineitem/` | List or create line items |
| `GET` / `PUT` / `PATCH` / `DELETE` | `/api/lineitem/{id}/` | Retrieve, update, or delete a line Items |

### Payments
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/payment/` | List payments (read-only — payments are created by webhooks) |
| `GET` | `/api/payment/{id}/` |Retrieve a payment |

### Webhooks
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/webhooks/paystack/` |Receives Paystack webhook events (public, signature-verified) |

All authenticated endpoints require the `Authorization` header in this format:

```http
Authorization: Bearer your_access_token
```

## Example Usage

### Register a user

```bash
curl -X POST http://localhost:8000/api/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "alice",
    "email": "alice@example.com",
    "password": "Str0ng-Pass-2026",
    "password_confirm": "Str0ng-Pass-2026"
  }'
```

### Log in

```bash
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "alice",
    "password": "Str0ng-Pass-2026"
  }'
```

Example response:

```json
{
  "refresh": "your_refresh_token",
  "access": "your_access_token"
}
```
### Create an invoice with nested line items

```bash
curl -X POST http://localhost:8000/api/invoice/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your_access_token" \
  -d '{
    "client_id": 1,
    "currency": "NGN",
    "due_date": "2026-12-31",
    "line_items": [
      {"description": "Web Design", "quantity": 1, "unit_price": "50000.00"},
      {"description": "Hosting (1 year)", "quantity": 1, "unit_price": "20000.00"}
    ]
  }'
```
### Pay an invoice via Paystack

```bash
curl -X POST http://localhost:8000/api/invoice/1/pay/ \
  -H "Authorization: Bearer your_access_token"
```
Example response:

```json
{
  "authorization_url": "https://checkout.paystack.com/..."
}
```

## Running Tests

```bash
docker compose exec web pytest billing/tests/ -v
```

Expected: 8 tests passing.

Coverage includes:

- **Nested invoice creation** — creating an invoice with line items and verifying totals
- **Cross-user isolation** — users cannot see or modify other users' clients, invoices, or line items
- **Payment state** —  an already-paid invoice cannot be paid again
- **Paystack mocking** — verifies the payment view without hitting the external API
- **Anonymous access** — unauthenticated requests are blocked
- **Webhook security** — rejects requests without a valid HMAC signature

## Author

Adua Abdullahi

- GitHub: @abdullahi-adua
- Email: abdullahiadua6@gmail.com
