import math

from json_storage import StorageError
from workshop_service import WorkshopService


def ask_text(prompt):
    value = input(prompt).strip()
    if not value:
        raise ValueError("This value cannot be empty.")
    return value


def ask_amount(prompt):
    value = input(prompt).strip()
    try:
        amount = float(value)
    except ValueError as error:
        raise ValueError("Enter a valid number.") from error
    if not math.isfinite(amount):
        raise ValueError("Enter a finite number.")
    if amount < 0:
        raise ValueError("Amount cannot be negative.")
    return amount


def print_job_card(service, job):
    device = service.devices.get(job.device_id)
    technician = service.technicians.get(job.technician_id)
    device_description = (
        f"{device.brand} {device.model} ({device.device_type})"
        if device
        else "Unknown device"
    )
    technician_name = technician.name if technician else "Not assigned"
    print(
        f"\nJob: {job.job_card_id} | Customer: {job.customer_id} "
        f"| Device: {device_description}"
    )
    print(
        f"Problem: {job.problem} | Status: {job.status} "
        f"| Technician: {technician_name}"
    )
    print(
        f"Diagnosis: {job.diagnosis or 'Not entered'} "
        f"| Received: {job.received_date}"
    )
    print(
        f"Bill: Rs. {job.total_bill():.2f} | Paid: Rs. "
        f"{service.total_paid(job):.2f} | Balance: Rs. "
        f"{service.outstanding_balance(job):.2f} "
        f"| Payment: {service.payment_status(job)}"
    )
    payments = [
        payment
        for payment in service.payments.values()
        if payment.job_card_id == job.job_card_id
    ]
    for payment in payments:
        print(
            f"  Payment {payment.payment_id}: Rs. {payment.amount:.2f} "
            f"on {payment.payment_date}"
        )


def register_customer(service):
    customer = service.register_customer(
        ask_text("Name: "),
        ask_text("10-digit mobile number: "),
        ask_text("Email: "),
        ask_text("Address: "),
    )
    print(f"Customer registered. ID: {customer.customer_id}")


def register_device(service):
    device = service.register_device(
        ask_text("Customer ID: "),
        ask_text("Device type: "),
        ask_text("Brand: "),
        ask_text("Model: "),
    )
    print(f"Device registered. ID: {device.device_id}")


def register_technician(service):
    technician = service.register_technician(
        ask_text("Technician name: "),
        ask_text("10-digit mobile number: "),
    )
    print(f"Technician registered. ID: {technician.technician_id}")


def create_job_card(service):
    job = service.create_job_card(
        ask_text("Customer ID: "),
        ask_text("Device ID: "),
        ask_text("Problem description: "),
    )
    print(f"Job card created. ID: {job.job_card_id} | Status: {job.status}")


def view_all_job_cards(service):
    if not service.job_cards:
        print("No job cards have been registered.")
        return
    for job in service.job_cards.values():
        print_job_card(service, job)


def search_job_card(service):
    job_id = ask_text("Job card ID: ")
    job = service.job_cards.get(job_id)
    if not job:
        raise ValueError(f"Job card ID '{job_id}' was not found.")
    print_job_card(service, job)


def assign_technician(service):
    job = service.assign_technician(
        ask_text("Job card ID: "),
        ask_text("Technician ID: "),
    )
    print(f"Technician assigned to {job.job_card_id}.")


def update_repair_status(service):
    job = service.job_cards.get(ask_text("Job card ID: "))
    if not job:
        raise ValueError("Job card ID was not found.")
    if job.status == "Delivered":
        raise ValueError(f"{job.job_card_id} is already Delivered.")

    print(f"Current status: {job.status}")
    for number, status in enumerate(service.STATUSES, start=1):
        print(f"{number}. {status}")
    choice = ask_text("Choose the new status number: ")
    if not choice.isdigit() or not 1 <= int(choice) <= len(service.STATUSES):
        raise ValueError(
            f"Choose a number from 1 to {len(service.STATUSES)}."
        )
    new_status = service.STATUSES[int(choice) - 1]
    updated_job = service.update_status(job.job_card_id, new_status)
    print(f"Status updated to {updated_job.status}.")


def add_repair_charges(service):
    job = service.add_repair_charges(
        ask_text("Job card ID: "),
        ask_amount("Labour charge (Rs.): "),
        ask_amount("Spare-parts charge (Rs.): "),
        ask_amount("Other charge (Rs.): "),
        ask_text("Diagnosis: "),
    )
    print(f"Charges saved. Total bill: Rs. {job.total_bill():.2f}")


def record_payment(service):
    job_id = ask_text("Job card ID: ")
    job = service.job_cards.get(job_id)
    if not job:
        raise ValueError(f"Job card ID '{job_id}' was not found.")

    print(f"Outstanding balance: Rs. {service.outstanding_balance(job):.2f}")
    payment = service.record_payment(job_id, ask_amount("Payment amount (Rs.): "))
    print(
        f"Payment recorded. ID: {payment.payment_id} | "
        f"Status: {service.payment_status(job)} | "
        f"Balance: Rs. {service.outstanding_balance(job):.2f}"
    )


def view_pending_repairs(service):
    jobs = [
        job
        for job in service.job_cards.values()
        if job.status in {"Received", "In Progress"}
    ]
    if not jobs:
        print("There are no pending repairs.")
        return
    for job in jobs:
        print_job_card(service, job)


def view_completed_repairs(service):
    jobs = [
        job
        for job in service.job_cards.values()
        if job.status in {"Completed", "Delivered"}
    ]
    if not jobs:
        print("There are no completed repairs.")
        return
    for job in jobs:
        print_job_card(service, job)


def view_payment_summary(service):
    summary = service.payment_summary()
    print(f"Total billed: Rs. {summary['total_billed']:.2f}")
    print(f"Payments collected: Rs. {summary['total_collected']:.2f}")
    print(f"Pending customer payments: Rs. {summary['total_pending']:.2f}")


def view_customers(service):
    if not service.customers:
        print("No customers have been registered.")
        return
    for customer in service.customers.values():
        print(
            f"{customer.customer_id}: {customer.name} | {customer.mobile} "
            f"| {customer.email} | {customer.address}"
        )


def view_technician_jobs(service):
    if not service.technicians:
        print("No technicians have been registered.")
        return
    for technician_id, jobs in service.technician_jobs().items():
        technician = service.technicians[technician_id]
        print(f"\n{technician.name} ({technician_id}) - {len(jobs)} job(s)")
        if not jobs:
            print("  No jobs assigned.")
        for job in jobs:
            print(f"  {job.job_card_id}: {job.problem} [{job.status}]")


def show_reports_menu(service):
    while True:
        print("\n--- Reports ---")
        print("1. All registered customers")
        print("2. Technician-wise jobs")
        print("3. Payment summary")
        print("4. Back to main menu")
        choice = input("Choose an option: ").strip()
        if choice == "1":
            view_customers(service)
        elif choice == "2":
            view_technician_jobs(service)
        elif choice == "3":
            view_payment_summary(service)
        elif choice == "4":
            return
        else:
            print("Invalid choice. Enter a number from 1 to 4.")


def show_menu():
    print("\n=== Repair Workshop Management ===")
    print("1. Register Customer")
    print("2. Register Device")
    print("3. Create Repair Job Card")
    print("4. View All Job Cards")
    print("5. Search Job Card")
    print("6. Assign Technician")
    print("7. Update Repair Status")
    print("8. Add Repair Charges")
    print("9. Record Customer Payment")
    print("10. View Pending Repairs")
    print("11. View Completed Repairs")
    print("12. View Payment Summary")
    print("13. Register Technician")
    print("14. Reports")
    print("15. Exit")


def run():
    try:
        service = WorkshopService()
    except (StorageError, ValueError) as error:
        print(f"Could not load workshop records: {error}")
        return

    actions = {
        "1": register_customer,
        "2": register_device,
        "3": create_job_card,
        "4": view_all_job_cards,
        "5": search_job_card,
        "6": assign_technician,
        "7": update_repair_status,
        "8": add_repair_charges,
        "9": record_payment,
        "10": view_pending_repairs,
        "11": view_completed_repairs,
        "12": view_payment_summary,
        "13": register_technician,
        "14": show_reports_menu,
    }

    while True:
        show_menu()
        choice = input("Choose an option: ").strip()
        if choice == "15":
            print("Goodbye.")
            break
        action = actions.get(choice)
        if action is None:
            print("Invalid choice. Enter a number from 1 to 15.")
            continue
        try:
            action(service)
        except (ValueError, StorageError) as error:
            print(f"Unable to complete that action: {error}")


if __name__ == "__main__":
    run()
