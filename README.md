# Transfers Service

[![CI](https://github.com/Glorifiedmanatsa/transfers-service/actions/workflows/ci.yml/badge.svg)](https://github.com/Glorifiedmanatsa/transfers-service/actions/workflows/ci.yml)

A small USD money-transfer API. Customers send money to saved recipients. The fee is **3% of the amount, with a minimum of USD 2.00**, and the customer pays the amount plus the fee. Amounts must be between **USD 10 and USD 1,000**.

**Stack:** Python, FastAPI, PostgreSQL, pytest, Docker Compose, GitHub Actions.

## Contents

- [Where I focused](#where-i-focused)
- [Quick start](#quick-start)
- [Database schema](#database-schema)
- [SQL queries](#sql-queries)
- [API](#api)
- [Tests](#tests)
- [Design decisions](#design-decisions)
- [Assumptions](#assumptions)
- [Docker verification](#docker-verification)
- [Not finished and next steps](#not-finished-and-next-steps)
- [Project structure](#project-structure)

## Where I focused

I focused on **data**: the schema and the SQL. Business rules live in the database as well as in the API, so the data stays correct even if the API has a bug. The API, tests, Docker setup and CI all work at a basic but solid level.

## Quick start

### With Docker

```
cp .env.example .env
docker compose up --build
```

On Windows PowerShell use `Copy-Item .env.example .env` instead of `cp`.

Once it is running, the API is on port 8000 of your own machine and its interactive docs page is at `http://localhost:8000/docs` (these addresses only work on the machine running the service). The database image loads `schema.sql` and `seed.sql` on first start. To reset the data, run `docker compose down -v`.

### Without Docker

1. Install PostgreSQL and create a role and database:
   ```sql
   CREATE ROLE transfers LOGIN PASSWORD 'your-password';
   CREATE DATABASE transfers OWNER transfers;
   ```
2. Load the schema and sample data:
   ```
   psql -U transfers -d transfers -f schema.sql
   psql -U transfers -d transfers -f seed.sql
   ```
3. Copy `.env.example` to `.env` and put your password in it. `.env` is git-ignored.
4. Install and start:
   ```
   pip install -r requirements.txt
   uvicorn app.main:app --reload
   ```

## Database schema

```mermaid
erDiagram
    CUSTOMERS ||--o{ RECIPIENTS : owns
    CUSTOMERS ||--o{ TRANSFERS : initiates
    RECIPIENTS ||--o{ TRANSFERS : receives

    CUSTOMERS {
        bigint id PK
        text full_name
        text email UK
        timestamptz created_at
    }
    RECIPIENTS {
        bigint id PK
        bigint customer_id FK
        text full_name
        text account_number
        timestamptz created_at
    }
    TRANSFERS {
        bigint id PK
        bigint customer_id FK
        bigint recipient_id FK
        numeric amount
        numeric fee
        numeric total
        text status
        timestamptz created_at
    }
```

`recipients` has `UNIQUE (id, customer_id)`, and `transfers` has a composite foreign key `(recipient_id, customer_id)` pointing at it. This guarantees a transfer only uses a recipient that belongs to the same customer.

Other rules enforced by the database:

- `status` is one of `PENDING`, `PAID`, `FAILED`, `CANCELLED`
- `amount` is between 10 and 1000
- `fee` is at least 2
- `total = amount + fee`

## SQL queries

All three are in [`queries.sql`](queries.sql), with comments.

| Query | What it returns |
|---|---|
| (a) | PENDING transfers older than 1 hour, with customer and recipient names |
| (b) | Total amount and total fees per customer for the current month, highest first |
| (c) | Customers who have never sent a transfer |

Run them against the Docker database:

```
docker compose exec -T db psql -U transfers -d transfers < queries.sql
```

On PowerShell: `Get-Content queries.sql | docker compose exec -T db psql -U transfers -d transfers`

## API

The service serves an interactive docs page at `/docs` that lists every endpoint:

![API docs](docs/api-docs.png)

| Endpoint | Behaviour |
|---|---|
| `GET /health` | `{"status":"ok"}`, or 503 if the database is unreachable |
| `POST /transfers` | Body: `customerId`, `recipientId`, `amount`. Returns 201 with the saved PENDING transfer, or 400 with a clear message |
| `GET /transfers/{id}` | One transfer, or 404 |
| `PATCH /transfers/{id}/cancel` | Cancels a PENDING transfer. 409 if it is not PENDING, 404 if unknown |
| `GET /customers/{id}/transfers` | Newest first, optional `?status=`. 404 for an unknown customer |

Example:

```
POST /transfers
{"customerId": 1, "recipientId": 1, "amount": 100}
```

```
201 Created
{
  "id": 14,
  "customerId": 1,
  "recipientId": 1,
  "amount": 100.0,
  "fee": 3.0,
  "total": 103.0,
  "status": "PENDING",
  "createdAt": "2026-12-11T09:30:00.123456+02:00"
}
```

## Tests

The API tests use a real PostgreSQL database loaded with `schema.sql` and `seed.sql`.

```
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -v
```

There are 26 tests: 8 for the fee calculation and 18 for the API, including invalid input, boundary amounts, the 404 and 409 cases, ordering and the status filter. GitHub Actions runs them on every push against a fresh database.

## Design decisions

- **The database enforces "recipient belongs to customer"** with the composite foreign key above. The API checks it too, so callers get a clear 400.
- **Money uses `NUMERIC(12,2)` in the database and `Decimal` in Python**, never floats. Fees round half-up to the cent.
- **Indexes:** `(customer_id, created_at DESC)` for listing a customer's transfers, and a partial index on PENDING rows for the old-pending query.
- **Cancel is one atomic `UPDATE ... WHERE status = 'PENDING'`**, so two simultaneous cancels cannot both succeed.
- **All SQL is parameterised** to prevent SQL injection.
- **`ON DELETE RESTRICT`** on foreign keys, because financial history should not disappear when a customer is deleted.

## Assumptions

- Fee = max(3% of amount, 2.00), rounded to 2 decimals (half up). Total = amount + fee.
- Amounts of exactly 10 and 1000 are valid, with at most 2 decimal places. USD only.
- Invalid body input returns 400, including an unknown customer or a recipient that belongs to someone else. An unknown transfer, or an unknown customer in the list endpoint's URL, returns 404. An invalid `?status=` returns 400.
- Query (b) counts PENDING and PAID transfers only, because FAILED and CANCELLED money never moved. "This month" means the current calendar month in the database's time zone.
- No authentication in this first version.

## Docker verification

My development laptop has 4 GB of RAM and Docker Desktop could not run on it. I developed and tested the API against a local PostgreSQL install instead. The Docker setup is verified in CI: the `docker` job builds and starts the full stack with `docker compose up --build --wait`, then calls `/health` and creates a transfer.

## Not finished and next steps

- Only PENDING and CANCELLED transitions exist. Moving a transfer to PAID or FAILED is not implemented.
- Tests share one database and add rows on each run. I would isolate them with a test database or rolled-back transactions.
- Pagination for the list endpoint, authentication, idempotency keys to stop duplicate transfers, and a connection pool.
- Database migrations (for example Alembic) instead of plain SQL files.
- A simple web page that uses the API.

## Project structure

```
app/
  main.py        API endpoints
  db.py          database connection (settings from environment variables)
  fees.py        fee calculation
tests/
  test_fees.py   fee unit tests
  test_api.py    API tests
schema.sql       tables, constraints, indexes
seed.sql         sample data
queries.sql      the three SQL queries
Dockerfile       API image
Dockerfile.db    database image (loads schema and sample data)
docker-compose.yml
.env.example
.github/workflows/ci.yml
```

