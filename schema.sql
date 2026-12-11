-- Electricity Billing System : 3NF schema (5 tables)
PRAGMA foreign_keys = ON;

-- Tariff slabs per customer category. max_units NULL = no upper limit.
CREATE TABLE IF NOT EXISTS tariff_slab (
    slab_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    category      TEXT    NOT NULL CHECK (category IN ('DOMESTIC', 'COMMERCIAL')),
    min_units     INTEGER NOT NULL,
    max_units     INTEGER,
    rate_per_unit REAL    NOT NULL CHECK (rate_per_unit > 0)
);

CREATE TABLE IF NOT EXISTS customer (
    customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    phone       TEXT NOT NULL UNIQUE,
    address     TEXT NOT NULL,
    category    TEXT NOT NULL CHECK (category IN ('DOMESTIC', 'COMMERCIAL'))
);

-- One meter reading per customer per month.
CREATE TABLE IF NOT EXISTS meter_reading (
    reading_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id   INTEGER NOT NULL REFERENCES customer(customer_id),
    billing_month TEXT    NOT NULL,              -- 'YYYY-MM'
    prev_reading  INTEGER NOT NULL,
    curr_reading  INTEGER NOT NULL,
    UNIQUE (customer_id, billing_month),
    CHECK (curr_reading >= prev_reading)
);

-- One bill per reading. amount is stored as a snapshot because tariffs can change later.
CREATE TABLE IF NOT EXISTS bill (
    bill_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    reading_id INTEGER NOT NULL UNIQUE REFERENCES meter_reading(reading_id),
    amount     REAL    NOT NULL,
    due_date   TEXT    NOT NULL,
    status     TEXT    NOT NULL DEFAULT 'UNPAID' CHECK (status IN ('UNPAID', 'PAID'))
);

CREATE TABLE IF NOT EXISTS payment (
    payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    bill_id    INTEGER NOT NULL REFERENCES bill(bill_id),
    amount     REAL    NOT NULL,
    mode       TEXT    NOT NULL,                 -- CASH / UPI / CARD
    reference  TEXT    NOT NULL UNIQUE,
    paid_on    TEXT    NOT NULL
);
