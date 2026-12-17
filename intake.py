"""Local intake. Keep source coordinates and require review of every mapping."""

import base64, csv, io, re, zipfile
from decimal import Decimal as D
from openpyxl.utils import get_column_letter

names = [
    "Revenue",
    "Cost of goods sold",
    "Operating expenses",
    "Depreciation and amortization",
    "Interest expense",
    "Other income",
    "Other expenses",
    "Income tax expense",
    "Current assets",
    "Noncurrent assets",
    "Current liabilities",
    "Long-term liabilities",
    "Contributed equity",
    "Retained earnings",
    "Beginning cash",
    "Operating activities",
    "Investing activities",
    "Financing activities",
    "Estimated payments",
    "Permanent difference",
    "Temporary difference",
]
totals = [
    "Gross profit",
    "Income before taxes",
    "Net income",
    "Total assets",
    "Total liabilities",
    "Total equity",
    "Ending cash",
]
aliases = {
    "net sales": 0,
    "sales": 0,
    "total revenue": 0,
    "cost of revenue": 1,
    "cogs": 1,
    "rent": 2,
    "wages": 2,
    "utilities": 2,
    "supplies": 2,
    "selling general and administrative": 2,
    "depreciation": 3,
    "tax expense": 7,
    "total current assets": 8,
    "cash": 8,
    "cash and cash equivalents": 8,
    "accounts receivable": 8,
    "inventory": 8,
    "equipment": 9,
    "property plant and equipment net": 9,
    "accounts payable": 10,
    "total current liabilities": 10,
    "long term debt": 11,
    "common stock": 12,
    "owners equity": 12,
    "capital": 12,
    "beginning cash balance": 14,
    "gross margin": 21,
    "pretax income": 22,
    "income before income taxes": 22,
    "net earnings": 23,
    "cash at end of year": 27,
}


def norm(s):
    return re.sub("[^a-z0-9]+", " ", s.lower()).strip()


def parse(s):
    a = str(s).strip().replace("$", "").replace(",", "").strip()
    if a.startswith("(") and a.endswith(")"):
        a = "-" + a[1:-1].strip()
    if not re.fullmatch(r"[+-]?(?:\d+\.?\d*|\.\d+)", a):
        return None
    return D(a)


def sources(filename, raw):
    if len(raw) > 3000000:
        raise ValueError("Use a file smaller than 3 MB.")
    ext = filename.lower().split(".")[-1]
    if ext == "csv":
        yield "CSV", enumerate(csv.reader(io.StringIO(raw.decode("utf-8-sig"))), 1)
    elif ext == "xlsx":
        import openpyxl

        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if (
                len(z.filelist) > 500
                or sum(x.file_size for x in z.filelist) > 16000000
                or any(
                    x.filename.lower().endswith(".bin") or b"<!DOCTYPE" in z.read(x)
                    for x in z.filelist
                )
            ):
                raise ValueError("Oversized or active workbook. Export values to CSV.")
        book = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, keep_links=False)
        from openpyxl.worksheet._reader import WorkSheetParser

        def rows(sheet):
            with sheet._get_source() as stream:
                for i, cells in WorkSheetParser(
                    stream,
                    sheet._shared_strings,
                    date_formats=book._date_formats,
                    epoch=book.epoch,
                ).parse():
                    a = []
                    for c in cells:
                        if c["column"] > 300:
                            raise ValueError("Limit worksheets to 300 columns.")
                        a.extend([None] * (c["column"] - len(a)))
                        a[-1] = (
                            str(c["value"]) + " [percent]"
                            if book._cell_styles[c.get("style_id", 0)].numFmtId
                            in (9, 10)
                            else c["value"]
                        )
                    yield i, a

        for sheet in book:
            yield sheet.title, rows(sheet)
    elif ext == "pdf":
        from pypdf import PdfReader

        pdf = PdfReader(io.BytesIO(raw))
        if pdf.is_encrypted or len(pdf.pages) > 25:
            raise ValueError("Provide an unlocked text PDF with 25 pages or fewer.")
        for i, page in enumerate(pdf.pages):
            text = page.extract_text(extraction_mode="layout")
            if not text.strip():
                raise ValueError(f"Page {i+1} requires OCR. Use a text PDF or CSV.")
            yield "Page " + str(i + 1), enumerate(
                (
                    re.split(r"\s{2,}|\s+(?=[($+-]?\d[\d,.]*\)?(?:\s|$))", line.strip())
                    for line in text.splitlines()
                ),
                1,
            )
    else:
        raise ValueError("Use CSV, XLSX or a text PDF.")


def extract(p):
    raw = base64.b64decode(p["bytes"], validate=True)
    out = []
    notes = []
    count = 0
    for sheet, rows in sources(p["file"], raw):
        years = {}
        unit = 1
        cols = {}
        period = None
        for i, row in rows:
            count += 1
            if count > 1600 or len(out) > 450:
                raise ValueError(
                    "Split the file into smaller statements (450 amounts maximum)."
                )
            a = {
                j: str(x).strip()
                for j, x in enumerate(row)
                if x != None and str(x).strip()
            }
            if not a:
                continue
            line = " | ".join(a.values())
            if len(line) > 1500:
                raise ValueError("Long text detected. Export just the statement rows.")
            src = f"{sheet} · {i}"
            yrs = {j: int(v) for j, v in a.items() if re.fullmatch("20[0-9]{2}", v)}
            if (
                yrs
                and not any(c in cols for c in ["debit", "credit", "amount"])
                and (
                    len(yrs) == len(a)
                    or norm(next(iter(a.values())))
                    in ("year", "account", "description", "period", "fiscal year")
                )
            ):
                years.update(yrs)
                notes.append(src + " · " + line)
                continue
            if "million" in line.lower():
                unit = 1000000
            elif "thousand" in line.lower():
                unit = 1000
            if any(
                norm(v)
                in (
                    "amount",
                    "debit",
                    "credit",
                    "account",
                    "description",
                    "category",
                    "transaction id",
                )
                for v in a.values()
            ) and not any(parse(v) != None for v in a.values()):
                cols = {norm(v): j for j, v in a.items()}
                notes.append(src + " · " + line)
                continue
            vals = {
                j: v
                for j, v in a.items()
                if parse(v) != None
                or v.startswith("=")
                or v in ("—", "-", "–", "#REF!", "#N/A")
                or "[percent]" in v
            }
            label = next(
                (
                    a[cols[k]]
                    for k in ("category", "account", "description")
                    if k in cols and cols[k] in a
                ),
                next((v for j, v in a.items() if j not in vals), "Unlabeled"),
            )
            k = norm(label)
            cat = next(
                (j for j, n in enumerate(names + totals) if norm(n) == k),
                aliases.get(k, -1),
            )
            if k.startswith("net cash") and "activities" in k:
                cat = next((j for j in [15, 16, 17] if norm(names[j]) in k), -1)
            if not vals:
                notes.append(src + " · " + line)
                if (
                    cat >= 0
                    or any(re.search(r"[$%]|[0-9]", x) for x in a.values())
                    and not any(
                        w in line.lower()
                        for w in ["in millions", "in thousands", "year ended"]
                    )
                ):
                    out.append(
                        dict(
                            label=label,
                            cat=cat,
                            raw=line,
                            value="",
                            unit=unit,
                            year="",
                            ref=src,
                            line=line,
                            side="",
                            confidence="Check",
                            accepted=False,
                        )
                    )
                continue
            for j, v in vals.items():
                n = parse(v)
                side = next((k for k, col in cols.items() if col == j), "")
                if side in (
                    "id",
                    "transaction id",
                    "date",
                    "year",
                    "period",
                    "account number",
                ):
                    notes.append(src + " · " + line)
                    continue
                if (
                    n != None
                    and side in ("debit", "credit")
                    and ((cat in [0, 5, 10, 11, 12, 13]) == (side == "debit"))
                ):
                    n = -n
                year = years.get(j)
                if "year" in cols and a.get(cols["year"], "").isdigit():
                    year = int(a[cols["year"]])
                elif "date" in cols:
                    found = re.search(r"\b(20\d\d)\b", a.get(cols["date"], ""))
                    if found:
                        year = int(found[1])
                out.append(
                    dict(
                        label=label,
                        cat=cat,
                        raw=v,
                        value=str(n * unit) if n != None else "",
                        unit=unit,
                        year=year or "",
                        ref=f"{sheet} · {get_column_letter(j+1)}{i}",
                        line=line,
                        side=side,
                        confidence=(
                            "Check"
                            if cat < 0
                            or n == None
                            or not year
                            or sheet.startswith("Page ")
                            else "Matched"
                        ),
                        accepted=False,
                    )
                )
    if not out or len(out) > 450:
        raise ValueError(
            "No supported amount rows or too many values. Use a smaller labeled statement."
        )
    return dict(rows=out, notes=notes)
