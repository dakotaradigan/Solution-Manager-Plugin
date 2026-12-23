import unittest
from unittest import mock

from intake import notify
from intake.requests import EVENTS, Account, ValidationError, submit_request


def household_accounts():
    return [Account("taxable", "111-11-1111"), Account("ira", "111-11-1111"), Account("trust", "22-2222222")]


@mock.patch.dict("os.environ", SMART_INTAKE="on")
class S1SubmitRequestTest(unittest.TestCase):
    def test_s1_one_request_links_three_accounts(self):
        req = submit_request("Lee household", "rm@example.com", household_accounts())
        self.assertEqual([a.type for a in req.accounts], ["taxable", "ira", "trust"])

    def test_s1_missing_fields_named_and_not_submitted(self):
        events_before = len(EVENTS)
        accounts = [Account("taxable", ""), Account("", "111-11-1111")]
        with self.assertRaises(ValidationError) as ctx:
            submit_request("Lee household", "rm@example.com", accounts)
        self.assertEqual(ctx.exception.missing, ["account 1: tax_id", "account 2: type"])
        self.assertEqual(len(EVENTS), events_before)


@mock.patch.dict("os.environ", SMART_INTAKE="on")
class S3ReceiptTest(unittest.TestCase):
    def test_s3_receipt_id_shown_and_emailed(self):
        notify.OUTBOX.clear()
        req = submit_request("Lee household", "rm@example.com", household_accounts())
        self.assertRegex(req.id, r"^TR-\d{5}$")
        self.assertEqual(notify.OUTBOX[-1]["to"], "rm@example.com")
        self.assertIn(req.id, notify.OUTBOX[-1]["body"])
        self.assertEqual(EVENTS[-1], ("transition_request.submitted", {"id": req.id, "household": "Lee household"}))


if __name__ == "__main__":
    unittest.main()
