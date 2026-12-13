class Customer:
    def __init__(self, customer_id, name, mobile, email, address):
        self.customer_id = customer_id
        self.name = name
        self.mobile = mobile
        self.email = email
        self.address = address

    def to_dict(self):
        return {
            "customer_id": self.customer_id,
            "name": self.name,
            "mobile": self.mobile,
            "email": self.email,
            "address": self.address,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            data["customer_id"],
            data["name"],
            data["mobile"],
            data["email"],
            data["address"],
        )


class Device:
    def __init__(self, device_id, customer_id, device_type, brand, model):
        self.device_id = device_id
        self.customer_id = customer_id
        self.device_type = device_type
        self.brand = brand
        self.model = model

    def to_dict(self):
        return {
            "device_id": self.device_id,
            "customer_id": self.customer_id,
            "device_type": self.device_type,
            "brand": self.brand,
            "model": self.model,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            data["device_id"],
            data["customer_id"],
            data["device_type"],
            data["brand"],
            data["model"],
        )


class Technician:
    def __init__(self, technician_id, name, mobile):
        self.technician_id = technician_id
        self.name = name
        self.mobile = mobile

    def to_dict(self):
        return {
            "technician_id": self.technician_id,
            "name": self.name,
            "mobile": self.mobile,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(data["technician_id"], data["name"], data["mobile"])


class JobCard:
    def __init__(
        self,
        job_card_id,
        customer_id,
        device_id,
        problem,
        received_date,
        status="Received",
        technician_id=None,
        diagnosis="",
        labour_charge=0.0,
        spare_parts_charge=0.0,
        other_charge=0.0,
    ):
        self.job_card_id = job_card_id
        self.customer_id = customer_id
        self.device_id = device_id
        self.problem = problem
        self.received_date = received_date
        self.status = status
        self.technician_id = technician_id
        self.diagnosis = diagnosis
        self.labour_charge = labour_charge
        self.spare_parts_charge = spare_parts_charge
        self.other_charge = other_charge

    def total_bill(self):
        return round(
            self.labour_charge + self.spare_parts_charge + self.other_charge, 2
        )

    def to_dict(self):
        return {
            "job_card_id": self.job_card_id,
            "customer_id": self.customer_id,
            "device_id": self.device_id,
            "problem": self.problem,
            "received_date": self.received_date,
            "status": self.status,
            "technician_id": self.technician_id,
            "diagnosis": self.diagnosis,
            "labour_charge": self.labour_charge,
            "spare_parts_charge": self.spare_parts_charge,
            "other_charge": self.other_charge,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            data["job_card_id"],
            data["customer_id"],
            data["device_id"],
            data["problem"],
            data["received_date"],
            data.get("status", "Received"),
            data.get("technician_id"),
            data.get("diagnosis", ""),
            float(data.get("labour_charge", 0)),
            float(data.get("spare_parts_charge", 0)),
            float(data.get("other_charge", 0)),
        )


class Payment:
    def __init__(self, payment_id, job_card_id, amount, payment_date):
        self.payment_id = payment_id
        self.job_card_id = job_card_id
        self.amount = amount
        self.payment_date = payment_date

    def to_dict(self):
        return {
            "payment_id": self.payment_id,
            "job_card_id": self.job_card_id,
            "amount": self.amount,
            "payment_date": self.payment_date,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            data["payment_id"],
            data["job_card_id"],
            float(data["amount"]),
            data["payment_date"],
        )
