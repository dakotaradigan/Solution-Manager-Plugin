#!/usr/bin/env python3
"""Make research inputs readable, and say which ones are not. Standard library only.

    python3 sources.py product/features/<slug> research/ report.docx https://example.com/pricing

Text and CSV files stay where they are. A Word, PowerPoint, Excel, PDF or web page gets a
copy in <slug>/sources/: plain text, or a CSV file for each Excel sheet. The agents read
the copy, and the checker looks up each quote in it.

Prints one line for each input: its Location for the Sources table, or NOT READ and why.
"""

import csv
import html
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from datetime import date, datetime, timedelta
from html.parser import HTMLParser
from io import BytesIO, StringIO
from pathlib import Path
from xml.etree import ElementTree

SAVE_WORDS = "Open it with the Read tool and save its words in"
PICTURES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".heic", ".tif", ".tiff", ".bmp"}
MAX_PAGE_BYTES = 20_000_000


class NotRead(Exception):
    """The reason why an input cannot be read."""


def files(place):
    """The file itself, or every file in the folder. Hidden files and Office lock files do not count."""
    if Path(place).is_file():
        return [Path(place)]
    found = (p for p in sorted(Path(place).rglob("*")) if p.is_file())
    return [p for p in found if not any(part.startswith((".", "~$")) for part in p.relative_to(place).parts)]


# ---------------------------------------------------------------- one reader for each kind of file


def office_text(xml):
    """The text of a Word or PowerPoint part. A table row becomes one line, 'a | b | c'. Deleted text is not in it."""
    xml = re.sub(r"<mc:Fallback>.*?</mc:Fallback>", "", xml, flags=re.S)  # a second copy of a text box
    out, rows = [], 0
    for text, tag in re.findall(r"<[wa]:t(?: [^>]*)?>([^<]*)</|<(/?[wa]:(?:p|br|tab|tc|tr))\b[^>]*>", xml):
        tag = tag.replace("w:", "").replace("a:", "")
        rows += {"tr": 1, "/tr": -1}.get(tag, 0)
        line_end = " " if rows else "\n"
        out.append(text or {"/p": line_end, "br": line_end, "tab": " ", "/tc": " | ", "/tr": "\n"}.get(tag, ""))
    return html.unescape("".join(out))


def read_word(data):
    with zipfile.ZipFile(BytesIO(data)) as z:
        parts = [n for n in ("document", "footnotes", "endnotes", "comments") if f"word/{n}.xml" in z.namelist()]
        return "\n".join(("" if n == "document" else f"[{n}]\n") + office_text(z.read(f"word/{n}.xml").decode("utf-8")) for n in parts)


def read_powerpoint(data):
    with zipfile.ZipFile(BytesIO(data)) as z:
        found = [(int(m[2]), m[1] != "slides/slide", m[0]) for m in (re.fullmatch(r"ppt/(slides/slide|notesSlides/notesSlide)(\d+)\.xml", n) for n in z.namelist()) if m]
        return "\n".join(f"[{'notes' if notes else 'slide'} {n}]\n{office_text(z.read(name).decode('utf-8'))}" for n, notes, name in sorted(found))


def read_excel(data):
    """{sheet name: rows}. Dates become YYYY-MM-DD. A formula that Excel never computed stays a formula."""
    def parse(name):
        root = ElementTree.fromstring(z.read(name))
        for node in root.iter():
            node.tag = node.tag.rpartition("}")[2]
        return root

    def text(node):  # without the reading help of Japanese text (rPh)
        return "".join(t.text or "" for part in node if part.tag in ("t", "r") for t in part.iter("t"))

    def value(cell):
        kind, v, formula = cell.get("t", "n"), cell.findtext("v"), cell.findtext("f")
        if kind == "inlineStr":
            return text(cell.find("is"))
        if v is None:
            return f"={formula}" if formula else ""
        if kind == "s":
            return shared[int(v)]
        if kind == "n" and int(cell.get("s", 0)) in date_styles:
            when = start + timedelta(seconds=round(float(v) * 86400))
            return when.date().isoformat() if float(v) % 1 == 0 else when.isoformat(" ", "minutes")
        return {"0": "FALSE", "1": "TRUE"}[v] if kind == "b" else v

    with zipfile.ZipFile(BytesIO(data)) as z:
        names, book = z.namelist(), parse("xl/workbook.xml")
        shared = [text(si) for si in parse("xl/sharedStrings.xml").iter("si")] if "xl/sharedStrings.xml" in names else []
        date_styles = set()
        if "xl/styles.xml" in names:
            styles = parse("xl/styles.xml")
            custom = {f.get("numFmtId") for f in styles.iter("numFmt") if re.search(r"[dy]", re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', "", f.get("formatCode", "").lower()))}
            formats = [xf.get("numFmtId") for xf in styles.findall("cellXfs/xf")]
            date_styles = {i for i, f in enumerate(formats) if f in custom or f in {"14", "15", "16", "17", "22"}}
        properties = book.find("workbookPr")
        start = datetime(1904, 1, 1) if properties is not None and properties.get("date1904") in ("1", "true") else datetime(1899, 12, 30)
        targets = {r.get("Id"): r.get("Target") for r in parse("xl/_rels/workbook.xml.rels").iter("Relationship")}
        sheets = {}
        for sheet in book.iter("sheet"):
            target = targets[next(v for k, v in sheet.attrib.items() if k.endswith("}id"))]
            rows = []
            for row in parse(target.lstrip("/") if target.startswith("/") else f"xl/{target}").iter("row"):
                cells = {}
                for i, cell in enumerate(row.iter("c")):
                    letters = re.match(r"[A-Z]*", cell.get("r", ""))[0]
                    column = sum(26 ** n * (ord(c) - 64) for n, c in enumerate(reversed(letters))) - 1 if letters else i
                    cells[column] = value(cell)
                if any(cells.values()):
                    rows.append([cells.get(i, "") for i in range(max(cells) + 1)])
            if rows:
                sheets[sheet.get("name")] = rows
        return sheets


def read_pdf(data):
    if shutil.which("pdftotext"):
        done = subprocess.run(["pdftotext", "-enc", "UTF-8", "-", "-"], input=data, capture_output=True)
        if done.returncode:
            raise NotRead(f"pdftotext cannot open it ({done.stderr.decode(errors='replace').strip().splitlines()[-1]}).")
        pages = done.stdout.decode("utf-8", "replace").split("\f")[:-1]
    else:
        try:
            import pypdf
        except ImportError:
            raise NotRead(f"there is no PDF reader. Install poppler (it has pdftotext) or pypdf and try again. Or: {SAVE_WORDS}") from None
        try:
            pages = [page.extract_text() for page in pypdf.PdfReader(BytesIO(data)).pages]
        except Exception as why:  # pypdf has many error types
            raise NotRead(f"pypdf cannot open it ({why}).") from None
    return "\n".join(f"[page {n}]\n{page.strip() or '[no text on this page]'}\n" for n, page in enumerate(pages, 1)) if any(p.strip() for p in pages) else ""


class Page(HTMLParser):
    """The visible text of a web page, one line for each block."""
    HIDDEN = {"script", "style", "noscript", "template", "svg"}
    INLINE = {"a", "abbr", "b", "bdi", "cite", "code", "em", "font", "i", "mark", "q", "s", "small", "span", "strong", "sub", "sup", "time", "u", "wbr"}

    def __init__(self):
        super().__init__()
        self.hidden, self.out = 0, []

    def handle_starttag(self, tag, attrs):
        self.hidden += tag in self.HIDDEN
        self.out.append("" if tag in self.INLINE else " | " if tag in ("td", "th") else "\n")

    def handle_endtag(self, tag):
        self.hidden = max(0, self.hidden - (tag in self.HIDDEN))
        self.out.append("" if tag in self.INLINE or tag in ("td", "th") else "\n")

    def handle_data(self, data):
        if not self.hidden:
            self.out.append(re.sub(r"\s+", " ", data))


def read_html(data):
    page = Page()
    page.feed(decode(data) or "")
    page.close()
    return "".join(page.out)


def is_web(origin):
    return origin.startswith(("http://", "https://"))


def decode(data):
    """The text of a plain file, or None for a file that is not text."""
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", "replace")
    if b"\0" in data:
        return None
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", "replace")


EXCEL = {".xlsx", ".xlsm"}
READERS = {".docx": read_word, ".docm": read_word, ".pptx": read_powerpoint, ".pdf": read_pdf, ".html": read_html, ".htm": read_html}


# ---------------------------------------------------------------- the copies


def fetch(url):
    """(content, kind of file) of a web page."""
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; agentic-pm)"})
    try:
        with urllib.request.urlopen(request, timeout=30) as answer:
            data, kind = answer.read(MAX_PAGE_BYTES), answer.headers.get_content_type()
            charset = answer.headers.get_content_charset()
    except (OSError, ValueError) as why:  # URLError and HTTPError are OSErrors
        raise NotRead(f"the page does not open ({why}).") from None
    if len(data) == MAX_PAGE_BYTES:
        raise NotRead("it is larger than 20 MB.")
    if kind == "text/html" and charset:
        try:
            data = data.decode(charset, "replace").encode("utf-8")
        except LookupError:
            pass
    return data, {"text/html": ".html", "application/pdf": ".pdf"}.get(kind, Path(url.partition("?")[0]).suffix.lower())


def tidy(text):
    lines = (re.sub(r"[ \t\xa0]+", " ", line).strip(" |") for line in text.splitlines())
    return "\n".join(line for line in lines if line)


def slug(text):
    return re.sub(r"[^\w.]+", "-", text).strip("-.")[:100]


def as_csv(rows):
    out = StringIO()
    csv.writer(out, lineterminator="\n").writerows(rows)
    return out.getvalue()


def make_readable(origin, folder, written):
    """The Locations of one file or web page. Writes a copy when the original is not plain UTF-8 text."""
    if is_web(origin):
        data, suffix = fetch(origin)
        name, note = slug(re.sub(r"^https?://(www\.)?", "", origin)), f" (read {date.today()})"
    else:
        path = Path(origin).resolve()
        if not path.is_file() or not path.stat().st_size:
            raise NotRead("the file is empty." if path.is_file() else "there is no file here.")
        data, suffix, note = path.read_bytes(), path.suffix.lower(), ""
        inside = Path.cwd() in path.parents
        name = slug("/".join(path.relative_to(Path.cwd()).parts if inside else path.parts[-2:]))
    try:
        if suffix in EXCEL:
            copies = {f"{name}-{slug(sheet)}.csv": as_csv(rows) for sheet, rows in read_excel(data).items()}
        elif suffix in READERS:
            text = tidy(READERS[suffix](data))
            copies = {f"{name}.txt": f"From: {origin}{note}\n\n{text}\n"} if text else {}
        else:
            text = decode(data)
            if text is None and suffix not in PICTURES:
                raise NotRead(f"there is no reader for {suffix or 'this kind of file'}. Ask for a transcript, or for a PDF, Word, Excel or text file.")
            if text and not is_web(origin) and data in (text.encode("utf-8"), text.encode("utf-8-sig")):
                return [origin]
            copies = {name if suffix in (".csv", ".tsv") else f"{name}.txt": text} if text else {}
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError):
        raise NotRead("it is damaged, or it has a password.") from None
    if not copies:
        raise NotRead("the page is empty without a browser. Ask for a saved PDF." if is_web(origin) else f"there is no text in it. {SAVE_WORDS} {folder}/{name}.txt.")
    locations = []
    for file, text in copies.items():
        while file in written:
            file = f"2-{file}"
        written.add(file)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / file).write_text(text, encoding="utf-8")
        locations.append(f"{folder.name}/{file} (from {origin})")
    return locations


def main(argv):
    if len(argv) < 2 or not Path(argv[0]).parent.is_dir() or Path(argv[0]).is_file():
        sys.exit(__doc__.strip())
    written = set()
    for place in argv[1:]:
        for origin in [place] if is_web(place) else [p.as_posix() for p in files(place)] or [place]:
            try:
                print(*make_readable(origin, Path(argv[0]) / "sources", written), sep="\n")
            except (NotRead, OSError) as why:
                print(f"NOT READ: {origin}: {why}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
