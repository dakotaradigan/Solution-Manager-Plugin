import time
import unittest
from unittest import mock

from intake.files import upload_file
from intake.requests import Account

SCHWAB = "Symbol,Description,Quantity,Cost Basis\nAAPL,Apple,10,1500.00\nMSFT,Microsoft,5,\"1,250.50\"\n"
FIDELITY = "Symbol,Quantity,Last Price,Cost Basis Total\nVTI,20,250.00,4000.00\nBND,30,72.00,2100.00\n"


@mock.patch.dict("os.environ", SMART_INTAKE="on")
class S2ParseTest(unittest.TestCase):
    def test_s2_schwab_and_fidelity_csv_parsed(self):
        for name, text, custodian in (("schwab.csv", SCHWAB, "schwab"), ("fidelity.csv", FIDELITY, "fidelity")):
            with self.subTest(custodian=custodian):
                hf = upload_file(Account("taxable", "1"), name, text)
                self.assertEqual((hf.custodian, hf.status), (custodian, "parsed"))
                self.assertEqual(len(hf.positions), 2)
                self.assertTrue(all(p.quantity > 0 and p.cost_basis > 0 for p in hf.positions))
        self.assertEqual(upload_file(Account("ira", "1"), "s.csv", SCHWAB).positions[1].cost_basis, 1250.50)

    def test_s2_unmapped_position_listed_for_review(self):
        hf = upload_file(Account("taxable", "1"), "schwab.csv", SCHWAB + "ZZZZ,Unknown,3,30.00\n")
        self.assertEqual([p.raw_symbol for p in hf.for_review], ["ZZZZ"])
        self.assertEqual(len(hf.positions), 3)

    def test_s2_pdf_or_image_flagged_manual_parse(self):
        for name in ("statement.pdf", "scan.png"):
            with self.subTest(name=name):
                hf = upload_file(Account("trust", "1"), name, b"%binary%")
                self.assertEqual(hf.status, "manual parse")
                self.assertEqual(hf.positions, [])


@mock.patch.dict("os.environ", SMART_INTAKE="on")
class NfrTest(unittest.TestCase):
    def test_nfr_5000_lots_parsed_under_30_seconds(self):
        rows = "".join(f"AAPL,Apple,{i % 50 + 1},{i}.00\n" for i in range(5000))
        start = time.monotonic()
        hf = upload_file(Account("taxable", "1"), "big.csv", "Symbol,Description,Quantity,Cost Basis\n" + rows)
        self.assertLess(time.monotonic() - start, 30)
        self.assertEqual(len(hf.positions), 5000)

    def test_nfr_no_position_silently_dropped(self):
        text = SCHWAB + "ZZZZ,Unknown,3,30.00\nQQQQ,Unknown,1,1.00\n"
        hf = upload_file(Account("taxable", "1"), "schwab.csv", text)
        mapped = [p for p in hf.positions if p.mapped]
        self.assertEqual(hf.rows, len(mapped) + len(hf.for_review))


if __name__ == "__main__":
    unittest.main()
