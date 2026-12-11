"""Day 5 - Threads + locks.

Simulates a rush at the billing office: three counters (threads) try to
collect payment for the SAME bill at the same instant. Because
BillingService.pay_bill holds a threading.Lock around check-and-pay,
exactly one counter succeeds and the others are rejected - no double payment.
"""
import threading

from models import CashPayment


def simulate_payment_rush(service, bill_id, counters=3):
    bill = service.db.get_bill(bill_id)
    if bill is None:
        raise ValueError("Bill not found")
    results = []
    results_lock = threading.Lock()
    start_line = threading.Barrier(counters)      # all threads start together

    def counter(n):
        start_line.wait()
        try:
            pid, ref, _ = service.pay_bill(bill_id, CashPayment(), bill["amount"])
            outcome = f"Counter {n} [{threading.current_thread().name}]: SUCCESS receipt #{pid} ({ref})"
        except Exception as e:
            outcome = f"Counter {n} [{threading.current_thread().name}]: REJECTED - {e}"
        with results_lock:
            results.append(outcome)

    threads = [threading.Thread(target=counter, args=(i,), name=f"Counter-{i}")
               for i in range(1, counters + 1)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results
