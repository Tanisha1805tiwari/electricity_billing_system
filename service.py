"""Business logic: ties together DB, hash table, OOP models, files and the lock."""
import csv
import threading
from datetime import date, datetime, timedelta
from pathlib import Path

from algorithms import merge_sort
from data_structures import HashTable
from database import Database
from models import Customer, CashPayment

BASE_DIR = Path(__file__).resolve().parent
RECEIPT_DIR = BASE_DIR / "receipts"
REPORT_DIR = BASE_DIR / "reports"
LOG_FILE = BASE_DIR / "activity.log"
SAMPLE_FILE = BASE_DIR / "sample_customers.csv"


class BillingService:
    DUE_DAYS = 15

    def __init__(self, db=None):
        self.db = db or Database()
        self.lock = threading.Lock()          # guards every write to the shared connection
        self.by_phone = HashTable()           # phone -> customer_id
        for row in self.db.all_customers():
            self.by_phone.put(row["phone"], row["customer_id"])

    # ---------- file handling ----------
    def log(self, message):
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} | {message}\n")

    def export_receipt(self, payment_id, bill, method, reference, paid_on):
        RECEIPT_DIR.mkdir(exist_ok=True)
        path = RECEIPT_DIR / f"receipt_{payment_id}.txt"
        lines = [
            "=========== ELECTRICITY BILL RECEIPT ===========",
            f"Receipt No   : {payment_id}",
            f"Reference    : {reference}",
            f"Customer     : {bill['name']} (#{bill['customer_id']}, {bill['category']})",
            f"Bill ID      : {bill['bill_id']}",
            f"Month        : {bill['billing_month']}",
            f"Readings     : {bill['prev_reading']} -> {bill['curr_reading']} ({bill['units']} units)",
            f"Amount Paid  : Rs.{bill['amount']:.2f}",
            f"Payment Mode : {method.mode}",
            f"Paid On      : {paid_on}",
            "================================================",
        ]
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        return path

    def export_csv(self, name, rows):
        rows = [dict(r) for r in rows]
        if not rows:
            return None
        REPORT_DIR.mkdir(exist_ok=True)
        path = REPORT_DIR / f"{name}_{datetime.now():%Y%m%d_%H%M%S}.csv"
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        return path

    # ---------- customers ----------
    def register_customer(self, name, phone, address, category):
        if phone in self.by_phone:
            raise ValueError("A customer with this phone number already exists")
        with self.lock:
            cid = self.db.add_customer(name, phone, address, category)
        self.by_phone.put(phone, cid)
        self.log(f"Registered customer #{cid} {name} ({category})")
        return cid

    def find_customer(self, customer_id):
        row = self.db.get_customer(customer_id)
        return Customer.from_row(row) if row else None

    def find_by_phone(self, phone):
        cid = self.by_phone.get(phone)          # O(1) average
        return self.find_customer(cid) if cid else None

    # ---------- billing ----------
    def generate_bill(self, customer_id, month, curr_reading):
        customer = self.find_customer(customer_id)
        if customer is None:
            raise ValueError("Customer not found")
        prev = self.db.last_reading(customer_id)
        if curr_reading < prev:
            raise ValueError(f"Current reading cannot be less than previous reading ({prev})")
        units = curr_reading - prev
        amount = customer.calculate_bill(units, self.db.get_slabs(customer.category))  # polymorphism
        due = (date.today() + timedelta(days=self.DUE_DAYS)).isoformat()
        with self.lock:
            bill_id = self.db.create_reading_and_bill(customer_id, month, prev, curr_reading, amount, due)
        self.log(f"Bill #{bill_id} for customer #{customer_id} {month}: {units} units, Rs.{amount:.2f}")
        return bill_id, units, amount

    def pay_bill(self, bill_id, method, amount):
        # The lock makes "check status -> insert payment -> mark paid" atomic across threads.
        with self.lock:
            bill = self.db.get_bill(bill_id)
            if bill is None:
                raise ValueError("Bill not found")
            reference = method.process(amount)
            paid_on = f"{datetime.now():%Y-%m-%d %H:%M:%S}"
            payment_id = self.db.record_payment(bill_id, amount, method.mode, reference, paid_on)
        self.log(f"Payment #{payment_id} for bill #{bill_id}: Rs.{amount:.2f} via {method.mode} ({reference})")
        path = self.export_receipt(payment_id, bill, method, reference, paid_on)
        return payment_id, reference, path

    def ranked_defaulters(self):
        rows = [dict(r) for r in self.db.unpaid_bills()]
        return merge_sort(rows, key=lambda r: r["amount"], reverse=True)

    # ---------- sample data (reads a CSV file) ----------
    def load_sample_data(self, path=SAMPLE_FILE):
        added = 0
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["phone"] in self.by_phone:
                    continue
                cid = self.register_customer(row["name"], row["phone"], row["address"], row["category"])
                oct_bill, _, oct_amt = self.generate_bill(cid, "2026-10", int(row["oct_reading"]))
                self.generate_bill(cid, "2026-11", int(row["nov_reading"]))
                if added % 2 == 0:                           # every other customer paid October
                    self.pay_bill(oct_bill, CashPayment(), oct_amt)
                added += 1
        return added
