import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import json_storage
import main
from json_storage import StorageError
from workshop_service import WorkshopService


class WorkshopServiceTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.original_data_directory = json_storage.DATA_DIRECTORY
        json_storage.DATA_DIRECTORY = Path(self.temporary_directory.name) / "data"
        self.addCleanup(
            setattr,
            json_storage,
            "DATA_DIRECTORY",
            self.original_data_directory,
        )
        self.service = WorkshopService()

    def register_customer_and_device(self):
        customer = self.service.register_customer(
            "Ravi", "9876543210", "ravi@example.com", "Main Street"
        )
        device = self.service.register_device(
            customer.customer_id, "Laptop", "HP", "ProBook"
        )
        return customer, device

    def create_job_card(self):
        customer, device = self.register_customer_and_device()
        return self.service.create_job_card(
            customer.customer_id, device.device_id, "Laptop is not charging"
        )

    def test_registration_generates_ids_and_links_records(self):
        customer, device = self.register_customer_and_device()
        job = self.service.create_job_card(
            customer.customer_id, device.device_id, "Not charging"
        )

        self.assertEqual(customer.customer_id, "C001")
        self.assertEqual(device.customer_id, customer.customer_id)
        self.assertEqual(job.status, "Received")
        self.assertEqual(job.device_id, device.device_id)

    def test_device_must_belong_to_selected_customer(self):
        first_customer, device = self.register_customer_and_device()
        second_customer = self.service.register_customer(
            "Mina", "9876543212", "mina@example.com", "Oak Road"
        )

        with self.assertRaisesRegex(ValueError, "does not belong"):
            self.service.create_job_card(
                second_customer.customer_id, device.device_id, "Screen damaged"
            )

        self.assertEqual(len(self.service.job_cards), 0)
        self.assertIn(first_customer.customer_id, self.service.customers)

    def test_invalid_customer_details_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "mobile number"):
            self.service.register_customer(
                "Ravi", "123", "ravi@example.com", "Main Street"
            )
        with self.assertRaisesRegex(ValueError, "email"):
            self.service.register_customer(
                "Ravi", "9876543210", "not-an-email", "Main Street"
            )

        self.assertEqual(len(self.service.customers), 0)

    def test_charges_payments_and_delivery_rules(self):
        job = self.create_job_card()
        technician = self.service.register_technician(
            "Technician A", "9876543211"
        )
        self.service.assign_technician(job.job_card_id, technician.technician_id)
        self.service.add_repair_charges(
            job.job_card_id, 500, 300, 0, "Charging port issue"
        )

        first_payment = self.service.record_payment(job.job_card_id, 500)
        self.assertEqual(self.service.payment_status(job), "Partially Paid")
        self.assertEqual(self.service.outstanding_balance(job), 300)
        with self.assertRaisesRegex(ValueError, "exceeds"):
            self.service.record_payment(job.job_card_id, 301)

        self.service.update_status(job.job_card_id, "Completed")
        with self.assertRaisesRegex(ValueError, "full bill is paid"):
            self.service.update_status(job.job_card_id, "Delivered")

        second_payment = self.service.record_payment(job.job_card_id, 300)
        self.assertNotEqual(first_payment.payment_id, second_payment.payment_id)
        self.assertEqual(self.service.payment_status(job), "Paid")
        self.service.update_status(job.job_card_id, "Delivered")

        with self.assertRaisesRegex(ValueError, "no outstanding balance"):
            self.service.record_payment(job.job_card_id, 1)
        with self.assertRaisesRegex(ValueError, "cannot be changed"):
            self.service.assign_technician(job.job_card_id, technician.technician_id)
        with self.assertRaisesRegex(ValueError, "cannot be changed"):
            self.service.update_status(job.job_card_id, "In Progress")

    def test_any_listed_status_can_be_selected_before_delivery(self):
        job = self.create_job_card()

        self.assertEqual(
            self.service.update_status(job.job_card_id, "Completed").status,
            "Completed",
        )
        self.assertEqual(
            self.service.update_status(job.job_card_id, "In Progress").status,
            "In Progress",
        )
        with self.assertRaisesRegex(ValueError, "Invalid status"):
            self.service.update_status(job.job_card_id, "Updated")

    def test_status_menu_shows_all_choices_and_updates_job(self):
        job = self.create_job_card()
        output = StringIO()
        with redirect_stdout(output), patch(
            "builtins.input",
            side_effect=[job.job_card_id, "3"],
        ):
            main.update_repair_status(self.service)

        self.assertEqual(job.status, "Completed")
        for status in self.service.STATUSES:
            self.assertIn(status, output.getvalue())

    def test_negative_charges_are_rejected_without_changing_bill(self):
        job = self.create_job_card()

        with self.assertRaisesRegex(ValueError, "non-negative"):
            self.service.add_repair_charges(
                job.job_card_id, -1, 100, 0, "Diagnosis"
            )

        self.assertEqual(job.total_bill(), 0)

    def test_payment_summary_separates_billed_collected_and_pending(self):
        job = self.create_job_card()
        self.service.add_repair_charges(job.job_card_id, 500, 300, 0, "Diagnosis")
        self.service.record_payment(job.job_card_id, 500)

        self.assertEqual(
            self.service.payment_summary(),
            {
                "total_billed": 800.0,
                "total_collected": 500.0,
                "total_pending": 300.0,
            },
        )

    def test_records_and_payment_history_survive_reload(self):
        job = self.create_job_card()
        self.service.add_repair_charges(job.job_card_id, 500, 300, 0, "Diagnosis")
        self.service.record_payment(job.job_card_id, 200)
        self.service.record_payment(job.job_card_id, 300)

        reloaded_service = WorkshopService()

        self.assertIn(job.job_card_id, reloaded_service.job_cards)
        self.assertEqual(len(reloaded_service.payments), 2)
        self.assertEqual(
            reloaded_service.total_paid(reloaded_service.job_cards[job.job_card_id]),
            500,
        )

    def test_missing_and_empty_files_are_handled(self):
        data_directory = json_storage.DATA_DIRECTORY
        (data_directory / "customers.json").write_text("", encoding="utf-8")
        reloaded_service = WorkshopService()
        self.assertEqual(reloaded_service.customers, {})

        for file_name in WorkshopService.FILES.values():
            self.assertTrue((data_directory / file_name).exists())

    def test_invalid_json_is_reported_instead_of_overwritten(self):
        customers_file = json_storage.DATA_DIRECTORY / "customers.json"
        customers_file.write_text("{invalid", encoding="utf-8")

        with self.assertRaises(StorageError):
            WorkshopService()

        self.assertEqual(customers_file.read_text(encoding="utf-8"), "{invalid")

    def test_menu_rejects_invalid_choice_and_exits(self):
        output = StringIO()
        with redirect_stdout(output), patch(
            "builtins.input", side_effect=["not-a-menu-choice", "15"]
        ):
            main.run()

        self.assertIn("Invalid choice", output.getvalue())
        self.assertIn("Goodbye.", output.getvalue())


if __name__ == "__main__":
    unittest.main()
