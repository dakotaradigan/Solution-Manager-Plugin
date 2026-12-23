import os
import unittest
from unittest import mock

from intake import notify
from intake.files import upload_file
from intake.requests import Account, create_request, submit_request
from intake.settings import FeatureOff


class SwitchTest(unittest.TestCase):
    @mock.patch.dict("os.environ")
    def test_switch_off_keeps_the_old_behavior(self):
        os.environ.pop("SMART_INTAKE", None)
        notify.OUTBOX.clear()
        account = Account("taxable", "111-11-1111")
        self.assertEqual(len(create_request("Lee household", "rm@example.com", account).accounts), 1)
        with self.assertRaises(FeatureOff):
            submit_request("Lee household", "rm@example.com", [account])
        with self.assertRaises(FeatureOff):
            upload_file(account, "schwab.csv", "Symbol,Quantity,Cost Basis\n")
        self.assertEqual((notify.OUTBOX, account.files), ([], []))


if __name__ == "__main__":
    unittest.main()
