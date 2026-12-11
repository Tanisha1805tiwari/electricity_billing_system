"""Day 1 - Menu-driven Electricity Billing System.
Run:  python main.py
"""
from datetime import datetime

from concurrency import simulate_payment_rush
from models import CashPayment, UPIPayment, CardPayment
from service import BillingService


# ---------------- input helpers ----------------
def ask_str(prompt, allow_empty=False):
    while True:
        value = input(prompt).strip()
        if value or allow_empty:
            return value
        print("  Value cannot be empty.")


def ask_int(prompt, minimum=None):
    while True:
        try:
            value = int(input(prompt).strip())
            if minimum is not None and value < minimum:
                print(f"  Enter a number >= {minimum}.")
                continue
            return value
        except ValueError:
            print("  Please enter a valid number.")


def ask_phone():
    while True:
        phone = ask_str("Phone (10 digits): ")
        if phone.isdigit() and len(phone) == 10:
            return phone
        print("  Phone must be exactly 10 digits.")


def ask_month():
    while True:
        month = ask_str("Billing month (YYYY-MM): ")
        try:
            datetime.strptime(month, "%Y-%m")
            return month
        except ValueError:
            print("  Use the format YYYY-MM, e.g. 2026-12.")


def fmt(v):
    return f"{v:.2f}" if isinstance(v, float) else ("" if v is None else str(v))


def print_table(rows):
    rows = [dict(r) for r in rows]
    if not rows:
        print("  (no records)")
        return
    headers = list(rows[0].keys())
    widths = {h: max(len(h), *(len(fmt(r[h])) for r in rows)) for h in headers}
    line = "-+-".join("-" * widths[h] for h in headers)
    print(" | ".join(h.upper().ljust(widths[h]) for h in headers))
    print(line)
    for r in rows:
        print(" | ".join(fmt(r[h]).ljust(widths[h]) for h in headers))


# ---------------- menu actions ----------------
def register_customer(svc):
    name = ask_str("Name: ")
    phone = ask_phone()
    address = ask_str("Address: ")
    category = "COMMERCIAL" if ask_str("Category 1) Domestic 2) Commercial: ") == "2" else "DOMESTIC"
    cid = svc.register_customer(name, phone, address, category)
    print(f"  Customer registered with ID {cid}.")


def find_customer(svc):
    customer = svc.find_by_phone(ask_phone())
    print(f"  Found: {customer}" if customer else "  No customer with that phone.")


def generate_bill(svc):
    cid = ask_int("Customer ID: ", 1)
    customer = svc.find_customer(cid)
    if not customer:
        print("  Customer not found.")
        return
    print(f"  {customer} | previous reading: {svc.db.last_reading(cid)}")
    month = ask_month()
    reading = ask_int("Current meter reading: ", 0)
    bill_id, units, amount = svc.generate_bill(cid, month, reading)
    print(f"  Bill #{bill_id} generated: {units} units -> Rs.{amount:.2f}")


def pay_bill(svc):
    bill_id = ask_int("Bill ID: ", 1)
    bill = svc.db.get_bill(bill_id)
    if not bill:
        print("  Bill not found.")
        return
    print(f"  {bill['name']} | {bill['billing_month']} | {bill['units']} units | "
          f"Rs.{bill['amount']:.2f} | {bill['status']}")
    if bill["status"] == "PAID":
        return
    choice = ask_str("Mode 1) Cash 2) UPI 3) Card: ")
    if choice == "2":
        method = UPIPayment(ask_str("UPI ID: "))
    elif choice == "3":
        method = CardPayment(ask_str("Card number: "))
    else:
        method = CashPayment()
    raw = ask_str(f"Amount [Enter = {bill['amount']:.2f}]: ", allow_empty=True)
    amount = float(raw) if raw else bill["amount"]
    pid, ref, path = svc.pay_bill(bill_id, method, amount)
    print(f"  Payment successful. Receipt #{pid}, ref {ref}\n  Receipt saved to {path}")


def bill_history(svc):
    print_table(svc.db.bill_history(ask_int("Customer ID: ", 1)))


def reports(svc):
    options = {
        "1": ("unpaid_bills", "Unpaid bills", svc.db.unpaid_bills),
        "2": ("revenue_by_category", "Revenue by category", svc.db.revenue_by_category),
        "3": ("monthly_consumption", "Monthly consumption", svc.db.monthly_consumption),
        "4": ("top_consumers", "Top consumers", svc.db.top_consumers),
        "5": ("payment_receipts", "Payment receipts", svc.db.payment_receipts),
    }
    for key, (_, title, _) in options.items():
        print(f"  {key}. {title}")
    choice = ask_str("Choose report: ")
    if choice not in options:
        print("  Invalid choice.")
        return
    name, title, query = options[choice]
    rows = query()
    print(f"\n--- {title} ---")
    print_table(rows)
    if rows and ask_str("Export to CSV? (y/n): ").lower() == "y":
        print(f"  Saved to {svc.export_csv(name, rows)}")


def defaulters(svc):
    print("\n--- Defaulters ranked by amount (merge sort) ---")
    print_table(svc.ranked_defaulters())


def concurrency_demo(svc):
    unpaid = svc.db.unpaid_bills()
    if not unpaid:
        print("  No unpaid bills to demo with.")
        return
    bill_id = unpaid[0]["bill_id"]
    print(f"  3 counters will try to pay bill #{bill_id} at the same time...")
    for line in simulate_payment_rush(svc, bill_id):
        print("  " + line)


def load_samples(svc):
    print(f"  Loaded {svc.load_sample_data()} new customers with Oct & Nov bills.")


MENU = [
    ("Register customer", register_customer),
    ("Find customer by phone", find_customer),
    ("View all customers", lambda s: print_table(s.db.all_customers())),
    ("Enter meter reading & generate bill", generate_bill),
    ("Pay bill", pay_bill),
    ("Customer bill history", bill_history),
    ("Reports", reports),
    ("Rank defaulters", defaulters),
    ("Concurrent payment demo (threads)", concurrency_demo),
    ("Load sample data from CSV", load_samples),
]


def main():
    svc = BillingService()
    while True:
        print("\n========== ELECTRICITY BILLING SYSTEM ==========")
        for i, (title, _) in enumerate(MENU, 1):
            print(f"{i:>2}. {title}")
        print(" 0. Exit")
        choice = ask_int("Enter choice: ", 0)
        if choice == 0:
            print("Goodbye!")
            break
        if choice > len(MENU):
            print("  Invalid choice.")
            continue
        try:
            MENU[choice - 1][1](svc)
        except ValueError as e:
            print(f"  Error: {e}")
        except Exception as e:                    # e.g. sqlite constraint errors
            print(f"  Operation failed: {e}")


if __name__ == "__main__":
    main()
