import unittest
from unittest import mock

from intake import notify
from intake.files import upload_file
from intake.requests import EVENTS, Account, ValidationError, record_step, submit_request

TAX_IDS = ["111-11-1111", "22-2222222"]


def household_accounts():
    accounts = [Account("taxable", TAX_IDS[0]), Account("ira", TAX_IDS[0]), Account("trust", TAX_IDS[1])]
    for account in accounts:
        upload_file(account, "schwab.csv", "Symbol,Quantity,Cost Basis\nAAPL,1,2.00\n")
    return accounts


@mock.patch.dict("os.environ", SMART_INTAKE="on")
class S1SubmitRequestTest(unittest.TestCase):
    def test_s1_one_request_links_three_accounts(self):
        req = submit_request("Lee household", "rm@example.com", household_accounts())
        self.assertEqual([a.type for a in req.accounts], ["taxable", "ira", "trust"])

    def test_s1_missing_fields_named_and_not_submitted(self):
        events_before = len(EVENTS)
        accounts = household_accounts()
        accounts[0].tax_id, accounts[1].type, accounts[2].files = "", "", []
        with self.assertRaises(ValidationError) as ctx:
            submit_request("Lee household", "rm@example.com", accounts)
        self.assertEqual(ctx.exception.missing, ["account 1: tax_id", "account 2: type", "account 3: file"])
        self.assertEqual(len(EVENTS), events_before)


@mock.patch.dict("os.environ", SMART_INTAKE="on")
class S3ReceiptTest(unittest.TestCase):
    def test_s3_receipt_id_shown_and_emailed(self):
        req = submit_request("Lee household", "rm@example.com", household_accounts())
        self.assertRegex(req.id, r"^TR-\d{5}$")
        self.assertEqual(notify.OUTBOX[-1]["to"], "rm@example.com")
        self.assertIn(req.id, notify.OUTBOX[-1]["body"])
        self.assertEqual(EVENTS[-1], ("transition_request.submitted", {"id": req.id}))

    def test_s3_step_times_stored_once(self):
        req = submit_request("Lee household", "rm@example.com", household_accounts())
        for step, name in (("complete", "completed_at"), ("proposal_sent", "proposal_sent_at")):
            with self.subTest(step=step):
                self.assertIsNone(getattr(req, name))
                record_step(req, step)
                first = getattr(req, name)
                self.assertGreaterEqual(first, req.submitted_at)
                record_step(req, step)
                self.assertEqual(getattr(req, name), first)

    def test_nfr_no_tax_id_in_emails_and_events(self):
        submit_request("Lee household", "rm@example.com", household_accounts())
        for personal in (*TAX_IDS, "Lee household"):
            self.assertNotIn(personal, str(notify.OUTBOX) + str(EVENTS))


if __name__ == "__main__":
    unittest.main()
