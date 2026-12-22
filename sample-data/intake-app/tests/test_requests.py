import unittest

from intake.requests import Account, create_request


class CreateRequestTest(unittest.TestCase):
    def test_creates_request_with_id(self):
        req = create_request("Lee household", "rm@example.com", Account("taxable", "123-45-6789"))
        self.assertTrue(req.id.startswith("TR-"))
        self.assertEqual(len(req.accounts), 1)


if __name__ == "__main__":
    unittest.main()
