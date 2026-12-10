-- Transfers service schema (PostgreSQL)

CREATE TABLE customers (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name   TEXT NOT NULL CHECK (length(trim(full_name)) > 0),
    email       TEXT NOT NULL UNIQUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE recipients (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id     BIGINT NOT NULL REFERENCES customers (id) ON DELETE RESTRICT,
    full_name       TEXT NOT NULL CHECK (length(trim(full_name)) > 0),
    account_number  TEXT NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- Needed so transfers can reference (recipient, customer) together.
    UNIQUE (id, customer_id)
);

CREATE TABLE transfers (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id   BIGINT NOT NULL REFERENCES customers (id) ON DELETE RESTRICT,
    recipient_id  BIGINT NOT NULL,
    amount        NUMERIC(12, 2) NOT NULL CHECK (amount BETWEEN 10 AND 1000),
    fee           NUMERIC(12, 2) NOT NULL CHECK (fee >= 2),
    total         NUMERIC(12, 2) NOT NULL,
    status        TEXT NOT NULL DEFAULT 'PENDING'
                  CHECK (status IN ('PENDING', 'PAID', 'FAILED', 'CANCELLED')),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),

    -- The recipient must belong to the same customer as the transfer.
    FOREIGN KEY (recipient_id, customer_id)
        REFERENCES recipients (id, customer_id) ON DELETE RESTRICT,

    -- Total must always equal amount + fee.
    CHECK (total = amount + fee)
);

-- Newest-first listing of one customer's transfers.
CREATE INDEX idx_transfers_customer_created
    ON transfers (customer_id, created_at DESC);

-- Fast lookup of PENDING transfers by age (only indexes pending rows).
CREATE INDEX idx_transfers_pending_created
    ON transfers (created_at) WHERE status = 'PENDING';
