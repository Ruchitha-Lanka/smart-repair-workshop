import math
import re
from datetime import date

from json_storage import StorageError, load_records, save_records
from models import Customer, Device, JobCard, Payment, Technician


class WorkshopService:
    FILES = {
        "customers": "customers.json",
        "devices": "devices.json",
        "technicians": "technicians.json",
        "job_cards": "job_cards.json",
        "payments": "payments.json",
    }

    STATUSES = ("Received", "In Progress", "Completed", "Delivered")

    def __init__(self):
        self.customers = self._load_collection("customers", Customer)
        self.devices = self._load_collection("devices", Device)
        self.technicians = self._load_collection("technicians", Technician)
        self.job_cards = self._load_collection("job_cards", JobCard)
        self.payments = self._load_collection("payments", Payment)

    def _load_collection(self, collection_name, model_class):
        records = load_records(self.FILES[collection_name])
        collection = {}

        try:
            for record in records:
                item = model_class.from_dict(record)
                item_id = self._record_id(collection_name, item)
                if item_id in collection:
                    raise ValueError(f"duplicate ID {item_id}")
                collection[item_id] = item
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(
                f"Invalid record in {self.FILES[collection_name]}: {error}"
            ) from error

        return collection

    @staticmethod
    def _record_id(collection_name, item):
        id_attributes = {
            "customers": "customer_id",
            "devices": "device_id",
            "technicians": "technician_id",
            "job_cards": "job_card_id",
            "payments": "payment_id",
        }
        return getattr(item, id_attributes[collection_name])

    def _save_collection(self, collection_name, collection, new_item=None):
        records = [item.to_dict() for item in collection.values()]
        if new_item is not None:
            records.append(new_item.to_dict())
        save_records(self.FILES[collection_name], records)

    @staticmethod
    def _require_text(value, label):
        value = value.strip()
        if not value:
            raise ValueError(f"{label} cannot be empty.")
        return value

    @staticmethod
    def _valid_mobile(mobile):
        if not re.fullmatch(r"[6-9]\d{9}", mobile):
            raise ValueError("Enter a valid 10-digit Indian mobile number.")

    @staticmethod
    def _valid_email(email):
        pattern = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
        if not re.fullmatch(pattern, email):
            raise ValueError("Enter a valid email address.")

    @staticmethod
    def _validate_money(value, label):
        if (
            not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value < 0
        ):
            raise ValueError(f"{label} must be a finite, non-negative number.")
        if round(value, 2) != value:
            raise ValueError(f"{label} can have at most two decimal places.")
        return round(value, 2)

    @staticmethod
    def _next_id(prefix, collection):
        highest_number = 0
        for item_id in collection:
            match = re.fullmatch(rf"{re.escape(prefix)}(\d+)", item_id)
            if match:
                highest_number = max(highest_number, int(match.group(1)))
        return f"{prefix}{highest_number + 1:03d}"

    @staticmethod
    def _get_record(collection, record_id, record_type):
        record_id = record_id.strip()
        if record_id not in collection:
            raise ValueError(f"{record_type} ID '{record_id}' was not found.")
        return collection[record_id]

    def register_customer(self, name, mobile, email, address):
        name = self._require_text(name, "Name")
        mobile = self._require_text(mobile, "Mobile number")
        email = self._require_text(email, "Email")
        address = self._require_text(address, "Address")
        self._valid_mobile(mobile)
        self._valid_email(email)

        customer = Customer(
            self._next_id("C", self.customers), name, mobile, email, address
        )
        self._save_collection("customers", self.customers, customer)
        self.customers[customer.customer_id] = customer
        return customer

    def register_device(self, customer_id, device_type, brand, model):
        self._get_record(self.customers, customer_id, "Customer")
        device_type = self._require_text(device_type, "Device type")
        brand = self._require_text(brand, "Brand")
        model = self._require_text(model, "Model")

        device = Device(
            self._next_id("D", self.devices),
            customer_id.strip(),
            device_type,
            brand,
            model,
        )
        self._save_collection("devices", self.devices, device)
        self.devices[device.device_id] = device
        return device

    def register_technician(self, name, mobile):
        name = self._require_text(name, "Technician name")
        mobile = self._require_text(mobile, "Mobile number")
        self._valid_mobile(mobile)

        technician = Technician(
            self._next_id("T", self.technicians), name, mobile
        )
        self._save_collection("technicians", self.technicians, technician)
        self.technicians[technician.technician_id] = technician
        return technician

    def create_job_card(self, customer_id, device_id, problem):
        customer = self._get_record(self.customers, customer_id, "Customer")
        device = self._get_record(self.devices, device_id, "Device")
        if device.customer_id != customer.customer_id:
            raise ValueError("The selected device does not belong to that customer.")
        problem = self._require_text(problem, "Problem description")

        job_card = JobCard(
            self._next_id("J", self.job_cards),
            customer.customer_id,
            device.device_id,
            problem,
            date.today().isoformat(),
        )
        self._save_collection("job_cards", self.job_cards, job_card)
        self.job_cards[job_card.job_card_id] = job_card
        return job_card

    def assign_technician(self, job_card_id, technician_id):
        job_card = self._get_record(self.job_cards, job_card_id, "Job card")
        technician = self._get_record(
            self.technicians, technician_id, "Technician"
        )
        if job_card.status == "Delivered":
            raise ValueError("A delivered job card cannot be changed.")

        previous_id = job_card.technician_id
        job_card.technician_id = technician.technician_id
        try:
            self._save_collection("job_cards", self.job_cards)
        except StorageError:
            job_card.technician_id = previous_id
            raise
        return job_card

    def update_status(self, job_card_id, new_status):
        job_card = self._get_record(self.job_cards, job_card_id, "Job card")
        new_status = self._require_text(new_status, "Status")
        if job_card.status == "Delivered":
            raise ValueError("A delivered job card cannot be changed.")
        if new_status not in self.STATUSES:
            choices = ", ".join(self.STATUSES)
            raise ValueError(f"Invalid status. Choose one of: {choices}.")
        if new_status == "Delivered" and self.outstanding_balance(job_card) > 0:
            raise ValueError(
                "The job cannot be delivered until its full bill is paid."
            )

        previous_status = job_card.status
        job_card.status = new_status
        try:
            self._save_collection("job_cards", self.job_cards)
        except StorageError:
            job_card.status = previous_status
            raise
        return job_card

    def add_repair_charges(
        self, job_card_id, labour_charge, spare_parts_charge, other_charge, diagnosis
    ):
        job_card = self._get_record(self.job_cards, job_card_id, "Job card")
        if job_card.status == "Delivered":
            raise ValueError("Charges cannot be changed after delivery.")

        charges = (
            self._validate_money(labour_charge, "Labour charge"),
            self._validate_money(spare_parts_charge, "Spare-parts charge"),
            self._validate_money(other_charge, "Other charge"),
        )
        diagnosis = self._require_text(diagnosis, "Diagnosis")
        new_total = round(sum(charges), 2)
        if new_total < self.total_paid(job_card):
            raise ValueError(
                "The new bill cannot be less than payments already recorded."
            )

        previous_values = (
            job_card.labour_charge,
            job_card.spare_parts_charge,
            job_card.other_charge,
            job_card.diagnosis,
        )
        (
            job_card.labour_charge,
            job_card.spare_parts_charge,
            job_card.other_charge,
            job_card.diagnosis,
        ) = (*charges, diagnosis)
        try:
            self._save_collection("job_cards", self.job_cards)
        except StorageError:
            (
                job_card.labour_charge,
                job_card.spare_parts_charge,
                job_card.other_charge,
                job_card.diagnosis,
            ) = previous_values
            raise
        return job_card

    def record_payment(self, job_card_id, amount):
        job_card = self._get_record(self.job_cards, job_card_id, "Job card")
        amount = self._validate_money(amount, "Payment")
        if amount <= 0:
            raise ValueError("Payment must be greater than zero.")
        balance = self.outstanding_balance(job_card)
        if balance <= 0:
            raise ValueError("This job card has no outstanding balance.")
        if amount > balance:
            raise ValueError(
                f"Payment exceeds the outstanding balance of Rs. {balance:.2f}."
            )

        payment = Payment(
            self._next_id("P", self.payments),
            job_card.job_card_id,
            amount,
            date.today().isoformat(),
        )
        self._save_collection("payments", self.payments, payment)
        self.payments[payment.payment_id] = payment
        return payment

    def total_paid(self, job_card):
        return round(
            sum(
                payment.amount
                for payment in self.payments.values()
                if payment.job_card_id == job_card.job_card_id
            ),
            2,
        )

    def outstanding_balance(self, job_card):
        return round(max(0.0, job_card.total_bill() - self.total_paid(job_card)), 2)

    def payment_status(self, job_card):
        paid = self.total_paid(job_card)
        total = job_card.total_bill()
        if total == 0:
            return "Paid"
        if paid == 0:
            return "Unpaid"
        if paid < total:
            return "Partially Paid"
        return "Paid"

    def payment_summary(self):
        total_billed = round(
            sum(job.total_bill() for job in self.job_cards.values()), 2
        )
        total_collected = round(
            sum(payment.amount for payment in self.payments.values()), 2
        )
        total_pending = round(
            sum(
                self.outstanding_balance(job) for job in self.job_cards.values()
            ),
            2,
        )
        return {
            "total_billed": total_billed,
            "total_collected": total_collected,
            "total_pending": total_pending,
        }

    def technician_jobs(self):
        result = {technician_id: [] for technician_id in self.technicians}
        for job_card in self.job_cards.values():
            if job_card.technician_id in result:
                result[job_card.technician_id].append(job_card)
        return result
