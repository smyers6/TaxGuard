from playwright.sync_api import sync_playwright
import os, io, openpyxl, tempfile
from pathlib import Path
from pypdf import PdfReader

with sync_playwright() as s, tempfile.TemporaryDirectory() as directory:
    b = s.chromium.launch(
        executable_path=os.environ.get("CHROME", "chromium"), args=["--no-sandbox"]
    )
    p = b.new_page(viewport=dict(width=1440, height=930))
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.set_default_timeout(20000)
    p.context.set_offline(True)
    p.goto(Path("TaxGuard-Demo.html").resolve().as_uri())
    p.wait_for_selector(".demoLine")
    p.wait_for_selector(".entry")

    def button(t):
        p.locator("#bodyLab").get_by_role("button", name=t, exact=True).first.click()

    def tab(t):
        p.locator("#modes").get_by_text(t, exact=True).click()

    def field(n):
        return p.locator("#bodyLab").get_by_label(n, exact=True).first

    def expect(t):
        p.locator("#bodyLab").get_by_text(t, exact=False).first.wait_for()

    def snap(n):
        p.screenshot(path="docs/screens/" + n + ".png")

    p.click("#stages button:nth-child(2)")
    p.wait_for_selector("text=$114,000.00")
    snap("desktop")
    p.click("#theme")
    snap("dark")
    p.click("#theme")
    p.click("#tour")
    expect("23,940")
    snap("overview")
    for w in (320, 390, 768, 1440):
        p.set_viewport_size(dict(width=w, height=900))
        for t in p.locator("#modes button").all_text_contents():
            tab(t)
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                t,
                w,
            )
    print("15 tabs x four widths")
    tab("Financial statements")
    field("Revenue").fill("500000")
    button("Apply statement values")
    expect("500,000")
    tab("Journal entries")
    for name, val in [
        ("Description", "Accrual"),
        ("Evidence", "A-1"),
        ("Debit USD", "1000"),
        ("Credit USD", "999"),
    ]:
        field(name).fill(val)
    button("Preview entry")
    p.wait_for_selector("#feedback.error")
    field("Credit USD").fill("1000")
    button("Preview entry")
    button("Post entry")
    expect("Accrual")
    snap("journal")
    tab("Tax analysis")
    expect("133,000")
    snap("analysis")
    tab("Journal entries")
    button("Undo")
    expect("inactive")
    button("Restore")
    expect("Undo")
    tab("Tax planning")
    field("Revenue change").fill("10000")
    expect("2,100.00")
    button("Keep scenario")
    expect("Remove Alternative 2")
    snap("planning")
    tab("Reports")
    for kind in ["PDF", "Excel"]:
        with p.expect_download() as d:
            button("Download " + kind)
        f = d.value.path()
        if kind == "Excel":
            wb = openpyxl.load_workbook(io.BytesIO(f.read_bytes()), data_only=True)
            assert wb["Adjustments"]["B5"].value == 133000
            assert wb["Tax calculations"]["E3"].value == 27930
            print(len(wb.sheetnames), "sheets")
        else:
            pdf = PdfReader(f)
            text = " ".join(a.extract_text() for a in pdf.pages)
            assert "27,930.00" in text and "133,000.00" in text
            print(len(pdf.pages), "PDF pages")
    p.click("#saveLab")
    p.reload()
    p.click("#start")
    expect("Start with")
    tab("Saved projects")
    button("Open")
    expect("27,930")
    tab("Workpapers")
    p.get_by_text("Capital gain or loss", exact=True).click()
    field("Verified basis").fill("900")
    field("Proceeds").fill("1200")
    p.locator("#bodyLab input[type=checkbox]").first.check()
    button("Calculate gain or loss")
    expect("300.00")
    tab("Settings")
    field("Entity").select_option("Partnership")
    button("Apply assumptions")
    expect("Start with")
    tab("Workpapers")
    p.locator("#bodyLab input[type=checkbox]").last.check()
    button("Allocate ordinary income")
    expect("66,500")
    tab("Settings")
    field("Tax year").select_option("2026")
    button("Apply assumptions")
    expect("Start with")
    tab("Compliance review")
    expect("Unsupported year")
    print(
        "adjustments, planning, offline reports, persistence, capital and partnership schedules, unsupported year"
    )
    tab("Saved projects")
    p.once("dialog", lambda d: d.accept())
    button("Delete")
    expect("No saved projects")
    button("New project")
    expect("Choose source")

    def upload(name, content):
        field("Choose source").set_input_files(
            dict(name=name, buffer=content, mimeType="application/octet-stream")
        )
        p.wait_for_function(
            'n=>document.querySelector("#bodyLab").textContent.includes(n)',
            arg=name + " ·",
        )

    upload(
        "sample.csv",
        b"Account,Amount\nRevenue,100000\nCost of goods sold,20000\nOperating expenses,10000\nPermanent difference,0\nTemporary difference,0",
    )
    button("Fill missing periods")
    button("Verify mapped rows")
    button("Apply mappings")
    p.wait_for_function(
        '()=>!document.querySelector("#feedback").textContent.includes("Checking")'
    )
    tab("Settings")
    p.locator("#bodyLab input[type=checkbox]").check()
    button("Apply assumptions")
    expect("14,700")
    tab("Sources")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.merge_cells("A1:D1")
    ws["A1"] = "in thousands"
    ws.append(["Account", None, 2025, 2024])
    ws.append(["Sales", None, 100, 200])
    buf = io.BytesIO()
    wb.save(buf)
    upload("books.xlsx", buf.getvalue())
    snap("import")
    from lab import pdf as compose

    upload("sample.pdf", compose({"Statement": [["Revenue    1200"]]}))
    print("3 imports", errors)
    assert not errors
