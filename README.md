# Electricity Billing System (Project 41 · Government · Beginner)

A menu-driven console application for an electricity board office: register consumers,
record monthly meter readings, generate slab-based bills, collect payments (Cash/UPI/Card),
print receipts and produce reports. Built in **Python 3** with **SQLite** (no installs needed).

## How to run
```bash
python main.py
```
Choose **10. Load sample data from CSV** first to get 6 customers with October and November bills.

## Project structure
| File | Purpose | Day |
|---|---|---|
| `main.py` | Menu loop, input validation, table printing | 1 |
| `service.py` | Business logic, file handling (receipts, CSV reports, log) | 1 |
| `data_structures.py` | Hash table with separate chaining (phone → customer ID) | 2 |
| `algorithms.py` | Merge sort (defaulter ranking) + slab tariff calculation | 3 |
| `schema.sql`, `database.py` | 3NF schema, 6 JOIN queries, transactions | 4 |
| `models.py` | Interfaces (`Billable`, `PaymentMethod`), inheritance, polymorphism | 5 |
| `concurrency.py` | Threads + lock: concurrent payment counters | 5 |
| `sample_customers.csv` | Sample input data | 1 |

Generated at runtime: `electricity.db`, `receipts/`, `reports/`, `activity.log`.

## Day-wise mapping
**Day 1 – Program basics.** Menu loop with functions and validated input. File handling: reads
`schema.sql` and `sample_customers.csv`, writes text receipts, CSV reports and an activity log.

**Day 2 – Data structure: Hash table.** Customers are looked up by phone number at the counter.
A hash table with chaining gives O(1) average `put/get/remove`, O(n) worst case; it doubles in
size when the load factor exceeds 0.75 (amortised O(1) insert).

**Day 3 – Algorithm: Merge sort.** Unpaid bills are ranked by amount (highest first) so the
board can chase the biggest defaulters. Time O(n log n) in best/average/worst case, space O(n),
stable. The slab tariff calculation is O(k) for k slabs.

**Day 4 – Database (3NF, 5 tables).**
```
customer (customer_id PK, name, phone UNIQUE, address, category)
tariff_slab (slab_id PK, category, min_units, max_units, rate_per_unit)
meter_reading (reading_id PK, customer_id FK, billing_month, prev_reading, curr_reading)
bill (bill_id PK, reading_id FK UNIQUE, amount, due_date, status)
payment (payment_id PK, bill_id FK, amount, mode, reference UNIQUE, paid_on)
```
Every non-key column depends only on its table's primary key: customer details are stored once,
a bill reaches its customer through its reading (no duplicated customer_id), and units are derived
(`curr - prev`) rather than stored. `bill.amount` is kept as a historical snapshot since tariffs change.

Queries with joins: (1) customer bill history, (2) unpaid bills, (3) revenue by category,
(4) monthly consumption and collection, (5) top consumers, (6) payment receipts.

Transaction: paying a bill runs `BEGIN → INSERT payment → UPDATE bill SET status='PAID' → COMMIT`.
If anything fails (wrong amount, bill already paid) it runs `ROLLBACK`, so a payment can never exist
without its bill being marked paid. Try paying a bill with a wrong amount to see the rollback.

**Day 5 – OOP + Threads.**
- `Billable` and `PaymentMethod` are interfaces (abstract base classes).
- `DomesticCustomer` and `CommercialCustomer` inherit from `Customer`; `CommercialCustomer`
  overrides `calculate_bill` to apply a minimum charge.
- `CashPayment`, `UPIPayment`, `CardPayment` implement `PaymentMethod` (polymorphism).
- Menu option 9 starts 3 threads that pay the **same** bill at the same instant. A
  `threading.Lock` makes check-and-pay atomic, so exactly one succeeds and the rest are rejected.

## Tariff used
| Category | Slabs (₹/unit) | Fixed charge | Duty |
|---|---|---|---|
| Domestic | 0–100: 3.00 · 101–200: 4.50 · 201–500: 6.00 · 500+: 7.50 | ₹50 | 5% |
| Commercial | 0–200: 7.00 · 200+: 8.50 (minimum bill ₹500) | ₹150 | 10% |

Example: domestic, 145 units → 100×3 + 45×4.5 = 502.50, + 5% duty 25.13, + 50 = **₹577.62**.

## Team
- Member 1 – 
- Member 2 – 
- Member 3 – 
