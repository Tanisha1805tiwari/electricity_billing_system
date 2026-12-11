"""Day 5 - OOP: interfaces (abstract base classes), inheritance, polymorphism."""
import random
from abc import ABC, abstractmethod

from algorithms import calculate_slab_amount


# ---------------- Interfaces ----------------
class Billable(ABC):
    @abstractmethod
    def calculate_bill(self, units, slabs):
        """Return the bill amount for the given units."""


class PaymentMethod(ABC):
    mode = "GENERIC"

    @abstractmethod
    def process(self, amount):
        """Process the payment and return a unique reference string."""


# ---------------- Customers ----------------
class Customer(Billable):
    CATEGORY = None
    FIXED_CHARGE = 0.0
    DUTY_RATE = 0.0          # electricity duty on energy charges

    def __init__(self, customer_id, name, phone, address):
        self.customer_id = customer_id
        self.name = name
        self.phone = phone
        self.address = address

    @property
    def category(self):
        return self.CATEGORY

    def calculate_bill(self, units, slabs):
        energy = calculate_slab_amount(units, slabs)
        duty = energy * self.DUTY_RATE
        return round(energy + duty + self.FIXED_CHARGE, 2)

    @staticmethod
    def from_row(row):
        cls = {"DOMESTIC": DomesticCustomer, "COMMERCIAL": CommercialCustomer}[row["category"]]
        return cls(row["customer_id"], row["name"], row["phone"], row["address"])

    def __str__(self):
        return f"#{self.customer_id} {self.name} ({self.category}) - {self.phone}"


class DomesticCustomer(Customer):
    CATEGORY = "DOMESTIC"
    FIXED_CHARGE = 50.0
    DUTY_RATE = 0.05


class CommercialCustomer(Customer):
    CATEGORY = "COMMERCIAL"
    FIXED_CHARGE = 150.0
    DUTY_RATE = 0.10
    MINIMUM_BILL = 500.0

    def calculate_bill(self, units, slabs):          # method overriding
        return max(super().calculate_bill(units, slabs), self.MINIMUM_BILL)


# ---------------- Payment methods ----------------
def _ref_number():
    return random.randint(100000, 999999)


class CashPayment(PaymentMethod):
    mode = "CASH"

    def process(self, amount):
        return f"CASH-{_ref_number()}"


class UPIPayment(PaymentMethod):
    mode = "UPI"

    def __init__(self, upi_id):
        if "@" not in upi_id or upi_id.startswith("@"):
            raise ValueError("Invalid UPI ID (expected name@bank)")
        self.upi_id = upi_id

    def process(self, amount):
        bank = self.upi_id.split("@")[1].upper()
        return f"UPI-{bank}-{_ref_number()}"


class CardPayment(PaymentMethod):
    mode = "CARD"

    def __init__(self, card_number):
        digits = card_number.replace(" ", "")
        if not (digits.isdigit() and len(digits) == 16):
            raise ValueError("Card number must have 16 digits")
        self.last4 = digits[-4:]          # never store the full card number

    def process(self, amount):
        return f"CARD-XX{self.last4}-{_ref_number()}"
