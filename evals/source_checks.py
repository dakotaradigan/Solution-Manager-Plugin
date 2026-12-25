"""Runs sources.py and facts.py on small made-up files of each kind. Used by run_evals.py.

The office files are made here, so that the repository holds no binary files.
"""

import csv
import html
import http.server
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import zipfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins" / "agentic-pm" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import facts  # noqa: E402

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
S = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
FOLDER = "product/features/x"


def zipped(path, parts):
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        for name, text in parts.items():
            z.writestr(name, text)


def word(path, *paragraphs, table=()):
    """A Word file. Each paragraph is split over two runs, as Word does."""
    runs = lambda t: "<w:p>" + "".join(f'<w:r><w:t xml:space="preserve">{html.escape(part)}</w:t></w:r>' for part in (t[:4], t[4:])) + "</w:p>"
    rows = "".join("<w:tr>" + "".join(f"<w:tc>{runs(c)}</w:tc>" for c in row) + "</w:tr>" for row in table)
    deleted = '<w:p><w:del w:id="1"><w:r><w:delText>This sentence was deleted.</w:delText></w:r></w:del></w:p>'
    zipped(path, {"word/document.xml": f"<w:document {W}><w:body>{''.join(map(runs, paragraphs))}<w:tbl>{rows}</w:tbl>{deleted}</w:body></w:document>",
                  "word/comments.xml": f"<w:comments {W}><w:comment>{runs('Legal has not seen this.')}</w:comment></w:comments>"})


def powerpoint(path):
    slide = lambda t: f'<p:sld xmlns:p="p" xmlns:a="a"><a:p><a:r><a:t>{t}</a:t></a:r></a:p></p:sld>'
    zipped(path, {"ppt/slides/slide10.xml": slide("Ten"), "ppt/slides/slide2.xml": slide("Churn &amp; growth"),
                  "ppt/notesSlides/notesSlide2.xml": slide("Do not promise a date")})


def excel(path):
    """Two sheets: one with a title, dates, a shared text, an empty cell and a formula, and one that is empty."""
    zipped(path, {
        "xl/workbook.xml": f'<workbook {S}><sheets><sheet name="Usage 2026" sheetId="1" r:id="r1"/><sheet name="Empty" sheetId="2" r:id="r2"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels": '<Relationships><Relationship Id="r1" Target="worksheets/sheet1.xml"/><Relationship Id="r2" Target="/xl/worksheets/sheet2.xml"/></Relationships>',
        "xl/sharedStrings.xml": f"<sst {S}><si><t>team</t></si><si><r><t>Sales, </t></r><r><t>EMEA</t></r></si></sst>",
        "xl/styles.xml": f'<styleSheet {S}><numFmts><numFmt numFmtId="164" formatCode="dd/mm/yyyy"/><numFmt numFmtId="165" formatCode="0.0&quot; days&quot;"/></numFmts>'
                         '<cellXfs><xf numFmtId="0"/><xf numFmtId="164"/><xf numFmtId="165"/></cellXfs></styleSheet>',
        "xl/worksheets/sheet1.xml": f"<worksheet {S}><sheetData>"
            '<row r="1"><c r="A1" t="inlineStr"><is><t>Usage report</t></is></c></row>'
            '<row r="3"><c r="A3" t="s"><v>0</v></c><c r="B3" t="str"><v>date</v></c><c r="D3" t="str"><v>days</v></c><c r="E3" t="str"><v>total</v></c></row>'
            '<row r="4"><c r="A4" t="s"><v>1</v></c><c r="B4" s="1"><v>46027</v></c><c r="D4" s="2"><v>4.5</v></c><c r="E4"><f>D4*2</f></c></row>'
            '<row r="5"><c r="A5" t="str"><v>Ops</v></c><c r="B5" s="1"><v>46028</v></c><c r="D5" s="2"><v>6.5</v></c><c r="E5"><f>D5*2</f><v>13</v></c></row></sheetData></worksheet>',
        "xl/worksheets/sheet2.xml": f"<worksheet {S}><sheetData/></worksheet>"})


def pdf(path, *lines):
    """A one-page PDF. With no lines it is like a scan: a page without text."""
    text = "BT /F1 12 Tf 14 TL 72 720 Td " + " ".join(f"({line}) Tj T*" for line in lines) + " ET"
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
               f"<< /Length {len(text)} >>\nstream\n{text}\nendstream", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = "%PDF-1.4\n", []
    for n, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{n} 0 obj\n{body}\nendobj\n"
    table = "".join(f"{o:010d} 00000 n \n" for o in offsets)
    path.write_text(f"{out}xref\n0 6\n0000000000 65535 f \n{table}trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{len(out)}\n%%EOF\n")


def read(tmp, *inputs, path=None):
    """(exit code, printed lines, {copy name: text}) of sources.py, run in the project folder."""
    (tmp / FOLDER).mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "no_proxy": "127.0.0.1", **({"PATH": path} if path else {})}
    done = subprocess.run([sys.executable, *(["-S"] if path else []), str(SCRIPTS / "sources.py"), FOLDER, *inputs], cwd=tmp, capture_output=True, text=True, env=env)
    if done.stderr:
        raise AssertionError(done.stderr.strip().splitlines()[-1])
    return done.returncode, done.stdout.splitlines(), {p.name: p.read_text(encoding="utf-8") for p in (tmp / FOLDER / "sources").glob("*")}


def text_stays(tmp):
    (tmp / "research" / "calls").mkdir(parents=True)
    (tmp / "research" / "calls" / "a.md").write_text("Notes")
    (tmp / "research" / "b.csv").write_text("a,b\n1,2\n")
    (tmp / "research" / ".DS_Store").write_bytes(b"\0")
    code, lines, copies = read(tmp, "research/")
    assert (code, sorted(lines), copies) == (0, ["research/b.csv", "research/calls/a.md"], {}), lines


def word_copy(tmp):
    word(tmp / "research" / "Q3 brief.docx", "Clients & prospects leave after 14 days.", table=[("Segment", "Share"), ("Small", "41%")])
    code, lines, copies = read(tmp, "research/")
    assert (code, lines) == (0, ["sources/research-Q3-brief.docx.txt (from research/Q3 brief.docx)"]), lines
    text = copies["research-Q3-brief.docx.txt"]
    for part in ("From: research/Q3 brief.docx", "Clients & prospects leave after 14 days.", "Small | 41%", "[comments]\nLegal has not seen this."):
        assert part in text, f"{part!r} is not in {text!r}"
    assert "was deleted" not in text, "a deleted sentence came back"


def powerpoint_copy(tmp):
    powerpoint(tmp / "deck.pptx")
    text = read(tmp, "deck.pptx")[2]["deck.pptx.txt"]
    assert text.endswith("[slide 2]\nChurn & growth\n[notes 2]\nDo not promise a date\n[slide 10]\nTen\n"), text


def excel_copy(tmp):
    excel(tmp / "usage.xlsx")
    code, lines, copies = read(tmp, "usage.xlsx")
    assert (code, list(copies)) == (0, ["usage.xlsx-Usage-2026.csv"]), (lines, copies)
    assert list(csv.reader(copies["usage.xlsx-Usage-2026.csv"].splitlines())) == [
        ["Usage report"], ["team", "date", "", "days", "total"], ["Sales, EMEA", "2026-01-05", "", "4.5", "=D4*2"], ["Ops", "2026-01-06", "", "6.5", "13"]], copies
    path = tmp / FOLDER / "sources" / "usage.xlsx-Usage-2026.csv"
    assert facts.compute(path, "mean(days where date >= 2026-01-05)") == 5.5


def pdf_copy(tmp):
    if not shutil.which("pdftotext"):
        return  # CI has no PDF reader. pdf_without_reader() covers that.
    pdf(tmp / "report.pdf", "The market grows by 8% a year,", "says the analyst.")
    pdf(tmp / "scan.pdf")
    code, lines, copies = read(tmp, "report.pdf", "scan.pdf")
    assert "The market grows by 8% a year,\nsays the analyst." in copies["report.pdf.txt"], copies
    assert code == 0 and lines[1].startswith("NOT READ: scan.pdf: there is no text in it. Open it with the Read tool"), lines


def pdf_without_reader(tmp):
    pdf(tmp / "report.pdf", "Hello")
    code, lines, copies = read(tmp, "report.pdf", path=str(tmp))
    assert code == 0 and "there is no PDF reader" in lines[0] and not copies, lines


def names_what_it_cannot_read(tmp):
    (tmp / "call.mp4").write_bytes(b"\0\1")
    (tmp / "board.png").write_bytes(b"\x89PNG\0")
    (tmp / "locked.docx").write_bytes(b"\xd0\xcf\x11\xe0\0")
    (tmp / "empty.txt").write_text("")
    code, lines, copies = read(tmp, "call.mp4", "board.png", "locked.docx", "empty.txt", "gone.md")
    wanted = ["no reader for .mp4", "save its words in product/features/x/sources/board.png.txt", "has a password", "the file is empty", "there is no file here"]
    assert code == 0 and not copies and len(lines) == 5 and all(l.startswith("NOT READ: ") and w in l for l, w in zip(lines, wanted)), lines


def web_page(tmp):
    page = ("<html><head><title>Pricing</title><style>p {}</style></head><body><script>var x = 'hidden';</script><h1>Plans</h1>"
            "<p>The <b>Team</b> plan costs\n €20 a month.</p><table><tr><td>Pro</td><td>€45</td></tr></table></body></html>").encode("cp1252")

    class Site(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200 if self.path == "/pricing" else 404)
            self.send_header("Content-Type", "text/html; charset=windows-1252")
            self.end_headers()
            self.wfile.write(page)

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        site = f"http://127.0.0.1:{server.server_port}"
        code, lines, copies = read(tmp, f"{site}/pricing", f"{site}/gone")
    finally:
        server.shutdown()
        server.server_close()
    text = next(iter(copies.values()))
    assert text.endswith("Pricing\nPlans\nThe Team plan costs €20 a month.\nPro | €45\n") and "hidden" not in text, text
    assert text.startswith(f"From: {site}/pricing (read 20") and lines[0].endswith(f"(from {site}/pricing)"), (text, lines)
    assert code == 0 and "404" in lines[1], lines


def other_encodings(tmp):
    (tmp / "old.csv").write_bytes("Größe;Zahl\nklein;2\n".encode("cp1252"))
    code, lines, _ = read(tmp, "old.csv")
    assert lines == ["sources/old.csv (from old.csv)"], lines
    assert facts.compute(tmp / FOLDER / "sources" / "old.csv", "count(Größe = klein)") == 1


def same_name_twice(tmp):
    for folder in ("a", "b"):
        word(tmp / "in" / f"{folder} x.docx" if folder == "a" else tmp / "in" / "a-x.docx", f"From folder {folder}")
    _, lines, copies = read(tmp, "in")
    assert len(copies) == 2 and len(set(lines)) == 2, (lines, list(copies))


CASES = [
    ("a text file stays where it is, and hidden files do not count", text_stays),
    ("a Word file: text, tables and comments, but no deleted text", word_copy),
    ("a PowerPoint file: slides and notes in order", powerpoint_copy),
    ("an Excel file: one CSV for each sheet, with real dates", excel_copy),
    ("a PDF, and a scan without text", pdf_copy),
    ("a computer without a PDF reader", pdf_without_reader),
    ("a file that nobody can read is named with a reason", names_what_it_cannot_read),
    ("a web page: only what a reader sees, with the date", web_page),
    ("a CSV with semicolons and an old encoding", other_encodings),
    ("two files with the same copy name", same_name_twice),
]


def run():
    """(name, problem or None) for each case."""
    results = []
    for name, case in CASES:
        with tempfile.TemporaryDirectory() as tmp:
            try:
                case(Path(tmp).resolve())
                results.append((name, None))
            except Exception as why:  # a crash is a failure, not a pass
                results.append((name, f"{type(why).__name__}: {why}"))
    return results


if __name__ == "__main__":
    for name, problem in run():
        print("FAIL" if problem else "PASS", name, problem or "")
