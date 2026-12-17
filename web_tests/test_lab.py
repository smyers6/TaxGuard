import base64, io, unittest, openpyxl
from decimal import Decimal as D
from lab import run, report, posted, pdf
from intake import extract, names
from pypdf import PdfReader


def read(data, name="case.csv"):
    return extract(dict(file=name, bytes=base64.b64encode(data)))


def company():
    v = [
        480000,
        210000,
        135000,
        15000,
        0,
        0,
        0,
        24000,
        180000,
        120000,
        70000,
        50000,
        90000,
        90000,
        30000,
        80000,
        -25000,
        -15000,
        20000,
        4000,
        -10000,
    ]
    return dict(
        name="Test",
        year="2025",
        entity="C corporation",
        jur="US federal",
        confirm=True,
        notes="Test case",
        log=[],
        plans=[],
        entries=[],
        rows=[
            dict(cat=i, label=names[i], value=x, ref="test", year=2025, accepted=True)
            for i, x in enumerate(v)
        ],
    )


def entry(kind="Books and tax"):
    return dict(
        date="2025-01-31",
        memo="Cost",
        ref="A",
        kind=kind,
        dr=2,
        cr=8,
        debit="1000",
        credit="1000",
        active=True,
    )


class Analysis(unittest.TestCase):
    def setUp(self):
        self.p = company()

    def test_basis(self):
        a = run(self.p)
        self.assertEqual(a["current"][1:4], [120000, 114000, 23940])
        self.assertEqual(a["current"][5], 3940)

    def test_journal(self):
        for k, b, t in [
            ("Books only", 119000, 114000),
            ("Books and tax", 119000, 113000),
            ("Temporary", 120000, 113000),
            ("Permanent", 120000, 113000),
        ]:
            self.p["entries"] = [entry(k)]
            r = run(self.p)
            self.assertEqual(r["gap"], 0)
            self.assertEqual(r["current"][1:3], [b, t])

    def test_unbalanced(self):
        with self.assertRaises(ValueError):
            posted(dict(entry(), debit=999))

    def test_reversal(self):
        self.p["entries"] = [entry(), dict(entry(), dr=8, cr=2)]
        self.assertEqual(run(self.p)["current"][3], 23940)

    def test_scope(self):
        for change in [
            dict(year=2026),
            dict(jur="State"),
            dict(confirm=False),
            dict(entity="Trust"),
        ]:
            self.assertIsNone(run(dict(self.p, **change))["current"][3])

    def test_incomplete(self):
        self.p["rows"].pop(1)
        self.assertIsNone(run(self.p)["current"][2])

    def test_unclassified(self):
        self.p["rows"][0]["cat"] = -1
        self.assertIsNone(run(self.p)["current"][2])

    def test_control_total(self):
        self.p["rows"].append(dict(self.p["rows"][0], cat=21, value=2000))
        self.assertIsNone(run(self.p)["current"][3])

    def test_duplicate(self):
        self.p["rows"].append(self.p["rows"][0])
        self.assertIsNone(run(self.p)["current"][3])

    def test_scenario(self):
        self.p["plans"] = [
            dict(name="rent", entity="C corporation", diff=[0, 10000, 0, 0])
        ]
        r = run(self.p)
        self.assertEqual(r["plans"][0][4], 21840)
        self.assertEqual(r["current"][3], 23940)

    def test_sign(self):
        self.p["rows"][1]["value"] = -100
        self.assertIsNone(run(self.p)["current"][2])

    def test_sole(self):
        self.p["entity"] = "Sole proprietor"
        self.assertEqual(
            run(self.p)["current"][4],
            (D(114000) * D(".9235") * D(".153")).quantize(D(".01")),
        )

    def test_cash(self):
        self.assertEqual(run(self.p)["after"][27], 70000)

    def test_csv_without_id(self):
        rows = read(b'Account,Amount\nRevenue,"$1,987.25"\nRent,(921)')["rows"]
        self.assertEqual([x["value"] for x in rows], ["1987.25", "-921"])

    def test_no_id_tb(self):
        rows = read(b"Account,Debit,Credit\nRevenue,,750\nRent,500,")["rows"]
        self.assertEqual([x["value"] for x in rows], ["750", "500"])

    def test_merged_years(self):
        book = openpyxl.Workbook()
        s = book.active
        s.merge_cells("A1:C1")
        s["A1"] = "USD in millions"
        s.append(["Account", None, 2025, 2024])
        s.append(["Revenue", None, 12, 10])
        s.append(["Gross profit", None, "=C3"])
        book.create_sheet("Cash").append(["Financing activities", "(500)"])
        f = io.BytesIO()
        book.save(f)
        a = read(f.getvalue(), "case.xlsx")["rows"]
        self.assertEqual(a[0]["value"], "12000000")
        self.assertEqual(a[1]["year"], 2024)
        self.assertIn("D3", a[1]["ref"])
        self.assertEqual(a[2]["value"], "")
        self.assertEqual(a[-1]["value"], "-500")

    def test_amount_like_year(self):
        self.assertEqual(
            read(b"Account,Amount\nRevenue,2025")["rows"][0]["value"], "2025"
        )

    def test_pdf(self):
        d = read(pdf({"Statement": [["Revenue    12000"]]}), "case.pdf")
        self.assertTrue(any(v["cat"] == 0 and v["value"] == "12000" for v in d["rows"]))

    def test_output(self):
        self.p["notes"] = "=SUM(1,2)"
        w = openpyxl.load_workbook(io.BytesIO(report(self.p, "xlsx")))
        self.assertFalse(w._external_links)
        self.assertEqual(w["Summary"]["B5"].data_type, "s")
        self.assertEqual(w["Adjustments"]["B5"].data_type, "f")
        self.assertIn(
            "23,940.00",
            "".join(
                p.extract_text()
                for p in PdfReader(io.BytesIO(report(self.p, "pdf"))).pages
            ),
        )
