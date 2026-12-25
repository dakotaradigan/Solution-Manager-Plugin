import time
import unittest
from unittest import mock

from intake.files import upload_file
from intake.requests import Account

SCHWAB = "Symbol,Description,Quantity,Cost Basis\nAAPL,Apple,10,1500.00\nMSFT,Microsoft,5,\"1,250.50\"\n"
FIDELITY = "Symbol|Quantity|Last Price|Cost Basis Total\nVTI|20|250.00|4000.00\nBND|30|72.00|2100.00\n"


def upload(text, name="holdings.csv"):
    return upload_file(Account("taxable", "1"), name, text)


@mock.patch.dict("os.environ", SMART_INTAKE="on")
class S2ReadFileTest(unittest.TestCase):
    def test_s2_schwab_and_fidelity_files_read(self):
        for text, custodian, numbers in ((SCHWAB, "schwab", [(10, 1500), (5, 1250.5)]), (FIDELITY, "fidelity", [(20, 4000), (30, 2100)])):
            with self.subTest(custodian=custodian):
                holdings = upload(text)
                self.assertEqual((holdings.custodian, holdings.status), (custodian, "parsed"))
                self.assertEqual([(p.quantity, p.cost_basis) for p in holdings.positions], numbers)
                self.assertEqual(holdings.for_review, [])

    def test_s2_unmapped_position_listed_for_review(self):
        holdings = upload(SCHWAB + "ZZZZ,Unknown,3,30.00\n")
        self.assertEqual([p.raw_symbol for p in holdings.for_review], ["ZZZZ"])
        self.assertEqual(len(holdings.positions), 3)

    def test_s2_missing_cost_basis_stays_empty_and_listed(self):
        for cell in ("", "N/A", "--"):
            with self.subTest(cell=cell):
                holdings = upload(FIDELITY + f"JNJ|7|150.00|{cell}\n")
                self.assertIsNone(holdings.positions[-1].cost_basis)
                self.assertEqual([p.raw_symbol for p in holdings.for_review], ["JNJ"])

    def test_s2_a_real_zero_is_not_missing(self):
        self.assertEqual(upload(SCHWAB + "BND,Bond,1,0.00\n").positions[-1].cost_basis, 0)

    def test_s2_lines_above_the_header_are_skipped(self):
        holdings = upload("Positions for account ...123\n\n" + SCHWAB)
        self.assertEqual([p.raw_symbol for p in holdings.positions], ["AAPL", "MSFT"])

    def test_s2_a_total_is_not_a_position(self):
        holdings = upload(SCHWAB + "TOTL,Total Bond ETF,6,240.00\nAccount Total,--,--,2990.50\n")
        self.assertEqual([p.raw_symbol for p in holdings.positions], ["AAPL", "MSFT", "TOTL"])

    def test_s2_pdf_or_image_flagged_manual_parse(self):
        for name, content in (("statement.pdf", b"%PDF-1.7 \xff"), ("scan.png", b"\x89PNG"), ("bny.xml", "<positions/>")):
            with self.subTest(name=name):
                holdings = upload(content, name)
                self.assertEqual((holdings.status, holdings.positions), ("manual parse", []))


@mock.patch.dict("os.environ", SMART_INTAKE="on")
class BadInputTest(unittest.TestCase):
    def test_sec_broken_file_does_not_stop_the_upload(self):
        never_ends = SCHWAB + '"AAPL,Apple,1,2\n' + "MSFT,Microsoft,1,2.00\n" * 10000
        self.assertEqual(upload(never_ends).status, "manual parse")

    def test_sec_strange_values_are_listed_for_review(self):
        for cells in ("=cmd|' /C calc'!A0,x,1,2", "<script>alert(1)</script>,x,1,2", "AAPL,Apple,inf,nan", "AAPL"):
            with self.subTest(cells=cells):
                self.assertEqual(len(upload(SCHWAB + cells + "\n").for_review), 1)


@mock.patch.dict("os.environ", SMART_INTAKE="on")
class NfrTest(unittest.TestCase):
    def test_nfr_5000_positions_read_in_30_seconds(self):
        start = time.monotonic()
        holdings = upload("Symbol,Quantity,Cost Basis\n" + "AAPL,1,2.00\n" * 5000)
        self.assertLessEqual(time.monotonic() - start, 30)
        self.assertEqual(len(holdings.positions), 5000)

    def test_nfr_no_row_lost(self):
        symbols = ["AAPL", "ZZZZ", "", "MSFT", "AAPL"]
        text = "Symbol,Quantity,Cost Basis\n" + "".join(f"{s},n/a,\n" for s in symbols)
        self.assertEqual([p.raw_symbol for p in upload(text).positions], symbols)


if __name__ == "__main__":
    unittest.main()
