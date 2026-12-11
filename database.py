"""Day 4 - SQLite database layer: schema, 6 JOIN queries and transactions."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "electricity.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"

DEFAULT_SLABS = [
    ("DOMESTIC", 0, 100, 3.00),
    ("DOMESTIC", 100, 200, 4.50),
    ("DOMESTIC", 200, 500, 6.00),
    ("DOMESTIC", 500, None, 7.50),
    ("COMMERCIAL", 0, 200, 7.00),
    ("COMMERCIAL", 200, None, 8.50),
]


class Database:
    def __init__(self, path=DB_PATH):
        # isolation_level=None -> we write BEGIN / COMMIT / ROLLBACK ourselves
        self.conn = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._init_schema()

    def _init_schema(self):
        with open(SCHEMA_PATH, encoding="utf-8") as f:          # file handling
            self.conn.executescript(f.read())
        if self.conn.execute("SELECT COUNT(*) FROM tariff_slab").fetchone()[0] == 0:
            self.conn.executemany(
                "INSERT INTO tariff_slab (category, min_units, max_units, rate_per_unit) "
                "VALUES (?, ?, ?, ?)", DEFAULT_SLABS)

    @contextmanager
    def transaction(self):
        self.conn.execute("BEGIN")
        try:
            yield self.conn
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    # ---------- customers ----------
    def add_customer(self, name, phone, address, category):
        cur = self.conn.execute(
            "INSERT INTO customer (name, phone, address, category) VALUES (?, ?, ?, ?)",
            (name, phone, address, category))
        return cur.lastrowid

    def get_customer(self, customer_id):
        return self.conn.execute(
            "SELECT * FROM customer WHERE customer_id = ?", (customer_id,)).fetchone()

    def all_customers(self):
        return self.conn.execute("SELECT * FROM customer ORDER BY customer_id").fetchall()

    # ---------- tariff / readings / bills ----------
    def get_slabs(self, category):
        rows = self.conn.execute(
            "SELECT min_units, max_units, rate_per_unit FROM tariff_slab "
            "WHERE category = ? ORDER BY min_units", (category,)).fetchall()
        return [(r["min_units"], r["max_units"], r["rate_per_unit"]) for r in rows]

    def last_reading(self, customer_id):
        row = self.conn.execute(
            "SELECT curr_reading FROM meter_reading WHERE customer_id = ? "
            "ORDER BY billing_month DESC LIMIT 1", (customer_id,)).fetchone()
        return row["curr_reading"] if row else 0

    def create_reading_and_bill(self, customer_id, month, prev, curr, amount, due_date):
        with self.transaction() as c:
            reading_id = c.execute(
                "INSERT INTO meter_reading (customer_id, billing_month, prev_reading, curr_reading) "
                "VALUES (?, ?, ?, ?)", (customer_id, month, prev, curr)).lastrowid
            bill_id = c.execute(
                "INSERT INTO bill (reading_id, amount, due_date) VALUES (?, ?, ?)",
                (reading_id, amount, due_date)).lastrowid
        return bill_id

    def get_bill(self, bill_id):
        return self.conn.execute("""
            SELECT b.bill_id, b.amount, b.due_date, b.status,
                   r.billing_month, r.prev_reading, r.curr_reading,
                   (r.curr_reading - r.prev_reading) AS units,
                   c.customer_id, c.name, c.category
            FROM bill b
            JOIN meter_reading r ON r.reading_id = b.reading_id
            JOIN customer c      ON c.customer_id = r.customer_id
            WHERE b.bill_id = ?""", (bill_id,)).fetchone()

    def record_payment(self, bill_id, amount, mode, reference, paid_on):
        """THE TRANSACTION: insert payment + mark bill PAID together.
        Any failure -> ROLLBACK, so we never get a payment without a paid bill
        (or a paid bill without a payment)."""
        with self.transaction() as c:
            bill = c.execute("SELECT amount, status FROM bill WHERE bill_id = ?",
                             (bill_id,)).fetchone()
            if bill is None:
                raise ValueError("Bill not found")
            if bill["status"] == "PAID":
                raise ValueError("Bill is already paid")
            payment_id = c.execute(
                "INSERT INTO payment (bill_id, amount, mode, reference, paid_on) "
                "VALUES (?, ?, ?, ?, ?)", (bill_id, amount, mode, reference, paid_on)).lastrowid
            if abs(bill["amount"] - amount) > 0.01:      # checked AFTER insert -> ROLLBACK undoes it
                raise ValueError(f"Amount must be exactly Rs.{bill['amount']:.2f} (payment rolled back)")
            c.execute("UPDATE bill SET status = 'PAID' WHERE bill_id = ?", (bill_id,))
        return payment_id

    # ---------- reports (all use JOINs) ----------
    def bill_history(self, customer_id):                                   # Q1
        return self.conn.execute("""
            SELECT b.bill_id, r.billing_month AS month, r.prev_reading AS prev,
                   r.curr_reading AS curr, (r.curr_reading - r.prev_reading) AS units,
                   b.amount, b.due_date, b.status
            FROM customer c
            JOIN meter_reading r ON r.customer_id = c.customer_id
            JOIN bill b          ON b.reading_id = r.reading_id
            WHERE c.customer_id = ?
            ORDER BY r.billing_month""", (customer_id,)).fetchall()

    def unpaid_bills(self):                                                # Q2
        return self.conn.execute("""
            SELECT b.bill_id, c.customer_id, c.name, c.phone,
                   r.billing_month AS month, b.amount, b.due_date
            FROM bill b
            JOIN meter_reading r ON r.reading_id = b.reading_id
            JOIN customer c      ON c.customer_id = r.customer_id
            WHERE b.status = 'UNPAID'
            ORDER BY b.due_date""").fetchall()

    def revenue_by_category(self):                                         # Q3
        return self.conn.execute("""
            SELECT c.category, COUNT(p.payment_id) AS payments,
                   ROUND(SUM(p.amount), 2) AS revenue
            FROM payment p
            JOIN bill b          ON b.bill_id = p.bill_id
            JOIN meter_reading r ON r.reading_id = b.reading_id
            JOIN customer c      ON c.customer_id = r.customer_id
            GROUP BY c.category""").fetchall()

    def monthly_consumption(self):                                         # Q4
        return self.conn.execute("""
            SELECT r.billing_month AS month, COUNT(*) AS bills,
                   SUM(r.curr_reading - r.prev_reading) AS total_units,
                   ROUND(SUM(b.amount), 2) AS total_billed,
                   ROUND(SUM(CASE WHEN b.status = 'PAID' THEN b.amount ELSE 0 END), 2) AS collected
            FROM meter_reading r
            JOIN bill b ON b.reading_id = r.reading_id
            GROUP BY r.billing_month
            ORDER BY r.billing_month""").fetchall()

    def top_consumers(self, limit=5):                                      # Q5
        return self.conn.execute("""
            SELECT c.customer_id, c.name, c.category,
                   SUM(r.curr_reading - r.prev_reading) AS total_units
            FROM customer c
            JOIN meter_reading r ON r.customer_id = c.customer_id
            GROUP BY c.customer_id
            ORDER BY total_units DESC
            LIMIT ?""", (limit,)).fetchall()

    def payment_receipts(self):                                            # Q6
        return self.conn.execute("""
            SELECT p.payment_id, p.paid_on, c.name, r.billing_month AS month,
                   p.amount, p.mode, p.reference
            FROM payment p
            JOIN bill b          ON b.bill_id = p.bill_id
            JOIN meter_reading r ON r.reading_id = b.reading_id
            JOIN customer c      ON c.customer_id = r.customer_id
            ORDER BY p.payment_id DESC""").fetchall()
