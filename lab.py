from decimal import Decimal as D
from pathlib import Path
import json, io
from taxguard.engine import money, rnd, valid_date
from release_rules import select, trace, revision
from intake import names, totals, extract

policy = json.loads((Path(__file__).parent / "config/tax_rules_2025.json").read_text())
ruleset=select(2025,'US federal')
if policy!=ruleset['policy']:raise ValueError('Unverified tax policy change')
rate = D(policy["corporate_rate"])
authority = "https://www.irs.gov/pub/irs-prior/i1120--2025.pdf"
se_source = "https://www.irs.gov/pub/irs-prior/f1040sse--2025.pdf"


def amt(x):
    return money(str(x).strip(), signed=True)


def posted(j):
    d, c = amt(j["debit"]), amt(j["credit"])
    if (
        d <= 0
        or d != c
        or j["dr"] == j["cr"]
        or not all(0 <= j[k] < 14 for k in ["dr", "cr"])
    ):
        raise ValueError(
            "Use two different accounts with equal positive debits and credits."
        )
    if (
        valid_date(j["date"]).year != 2025
        or not j["ref"].strip()
        or not j["memo"].strip()
    ):
        raise ValueError("Enter a 2025 date, description and evidence reference.")
    delta = [D(0)] * 21
    for i, a in [(j["dr"], d), (j["cr"], -c)]:
        delta[i] = a * (-1 if i in (0, 5, 10, 11, 12, 13) else 1)
    if j["kind"] in ["Permanent", "Temporary", "Books only"]:
        impact = calc(delta)[22]
        delta[20 if j["kind"] == "Temporary" else 19] += impact * (
            -1 if j["kind"] == "Books only" else 1
        )
        if j["kind"] != "Books only":
            delta[:14] = [D(0)] * 14
    elif j["kind"] != "Books and tax":
        raise ValueError("Unknown entry type.")
    if j["kind"] in ["Books only", "Books and tax"]:
        delta[13] += calc(delta)[23]
    return delta


def calc(v):
    gross = v[0] - v[1]
    pt = gross - sum(v[2:5]) + v[5] - v[6]
    return v + [
        gross,
        pt,
        pt - v[7],
        sum(v[8:10]),
        sum(v[10:12]),
        sum(v[12:14]),
        sum(v[14:18]),
    ]


def run(p):
    result=_run(p)
    result['trace']=trace(p,result)
    return result

def _run(p):
    issues = []

    def flag(
        t, reason, action, where="Financial statements", level="Block", amount=None
    ):
        issues.append([t, reason, action, where, level, amount])

    v = [D(0)] * 21
    seen = set()
    controls = []
    have = set()
    for r in p["rows"]:
        k = r["cat"]
        if r.get("decision") == "Rejected":
            flag(r["ref"], "Treatment rejected", "Resolve with documented replacement or exclude in Sources.", "Sources", "Review")
            continue
        if r.get("decision") == "Pending":
            flag(r["ref"], "Unresolved treatment", "Accept or reject the proposal.", "Deductions")
            continue
        if k == -2:
            continue
        if (
            not r.get("accepted")
            or k not in range(28)
            or not str(r["value"]).strip()
            or str(r["year"]) not in ["2024", "2025"]
        ):
            flag(
                r["ref"],
                "Unresolved source or period",
                "Correct the mapping or explicitly exclude the row.",
                "Sources",
            )
            continue
        if str(r["year"]) != "2025":
            continue
        x = amt(r["value"])
        key = (r["label"], k, x)
        if key in seen and not r.get("repeat"):
            flag(
                r["ref"],
                "Possible duplicate",
                "Confirm the repeated amount or exclude it.",
                "Sources",
                "Block",
                x,
            )
        seen.add(key)
        if k >= 21:
            controls.append((k, x, r["ref"]))
            continue
        v[k] += x
        have.add(k)
    if not {0, 1, 2}.issubset(have):
        flag(
            "Income statement",
            "Core inputs are incomplete",
            "Supply revenue, cost of sales and operating expenses. Enter zero where confirmed.",
        )
    a = calc(v)
    for k, x, ref in controls:
        if a[k] != x:
            flag(
                ref,
                totals[k - 21] + " disagrees with the mapped rows",
                "Reconcile the subtotal before proceeding.",
                "Sources",
                "Block",
                x - a[k],
            )
    if not set(range(8, 14)) <= have:
        flag(
            "Balance sheet",
            "Incomplete balances",
            "Add assets, liabilities and equity.",
            "Financial statements",
            "Review",
        )
    if not set(range(14, 18)) <= have:
        flag(
            "Cash flows",
            "Cash rollforward incomplete",
            "Add beginning cash and signed cash flows.",
            "Financial statements",
            "Review",
        )
    if not {19, 20} <= have:
        flag(
            "Tax adjustments",
            "Book and tax differences unconfirmed",
            "Enter both signed differences or confirmed zeros.",
        )
    if not have.intersection({0, 1, 2}) or not 18 in have:
        flag(
            "Payments",
            "No estimated payment balance",
            "Confirm payments or enter an explicit zero.",
            "Financial statements",
            "Review",
        )
    if not p.get("confirm"):
        flag(
            "Assumptions",
            "Scope has not been confirmed",
            "Review the federal assumptions.",
            "Settings",
        )
    if str(p["year"]) != "2025" or p["jur"] != "US federal":
        flag(
            "Scope",
            "Unsupported year or jurisdiction",
            "Use 2025 US federal or consult the relevant authority.",
            "Settings",
        )
    for j in p["entries"]:
        if j["active"]:
            v = [x + y for x, y in zip(v, posted(j))]
    b = calc(v)
    gap = b[24] - b[25] - b[26]
    if gap:
        flag(
            "Balance sheet",
            "Assets differ from liabilities plus equity",
            "Reconcile the opening balances.",
            "Trial balance",
            "Block",
            gap,
        )
    if not p.get("notes", "").strip():
        flag(
            "Evidence",
            "No preparation note",
            "Document assumptions and missing schedules.",
            "Settings",
            "Review",
        )
    if any(b[k] < 0 for k in [1, 2, 3, 4, 6, 7, 18]):
        flag(
            "Sign convention",
            "Costs and payments must be positive in the simplified model",
            "Inspect parentheses and debit or credit mapping.",
            "Sources",
        )
    if b[4]:
        flag(
            "Interest",
            "Interest limitation not modeled",
            "Confirm deductibility separately.",
            "Tax research",
            "Review",
            b[4],
        )
    if b[3] and 20 not in have:
        flag(
            "Depreciation",
            "Tax basis not confirmed",
            "Document timing differences.",
            "Financial statements",
            "Review",
            b[3],
        )
    if p["entity"] not in (
        "C corporation",
        "LLC · C election",
        "Sole proprietor",
        "S corporation",
        "Partnership",
        "LLC · disregarded",
    ):
        flag(
            "Classification",
            "Choose the tax classification",
            "Confirm an entity type.",
            "Settings",
        )
    if b[22] + b[19] + b[20] < 0:
        flag(
            "Loss", "NOL treatment outside scope", "Review loss rules.", "Tax research"
        )
    ok = not any(i[4] == "Block" for i in issues)

    def scenario(v, entity):
        t = v[22] + v[19] + v[20]
        corp = entity in ("C corporation", "LLC · C election")
        tax = rnd(t * rate) if ok and corp and t >= 0 else None
        se = None
        if (
            ok
            and entity in ("Sole proprietor", "LLC · disregarded")
            and 0 <= t <= D(200000)
        ):
            net = rnd(t * D(".9235"))
            se = (
                rnd(min(net, D(176100)) * D(".124") + net * D(".029"))
                if net >= 400
                else D(0)
            )
        return [
            entity,
            v[22],
            t if ok else None,
            tax,
            se,
            tax - v[18] if tax != None and 18 in have else None,
            v[22] - tax if tax != None else None,
        ]

    current = scenario(b, p["entity"])
    if ok and current[3] == None:
        flag(
            p["entity"],
            "Owner income tax is outside scope",
            "Inspect the entity comparison.",
            "Entity comparison",
            "Review",
        )
    plans = []
    for plan in p["plans"]:
        u = v.copy()
        for k, x in zip([0, 2, 3, 20], plan["diff"]):
            u[k] += amt(x)
        if min(u[0], u[2], u[3]) < 0:
            raise ValueError(
                "Scenario revenue, operating costs and depreciation must stay nonnegative."
            )
        plans.append([plan["name"]] + scenario(calc(u), plan["entity"]))
    prior = [D(0)] * 21
    prior_have = set()
    for r in p["rows"]:
        if (
            r.get("accepted")
            and str(r["year"]) == "2024"
            and r["cat"] in range(21)
            and r["value"] != ""
        ):
            prior[r["cat"]] += amt(r["value"])
            prior_have.add(r["cat"])
    prior_full = calc(prior)
    prior = [x if i in prior_have else None for i, x in enumerate(prior)]
    for i, required in enumerate(
        [[0, 1], range(7), range(8), [8, 9], [10, 11], [12, 13], range(14, 18)]
    ):
        prior.append(prior_full[21 + i] if set(required) <= prior_have else None)
    from taxguard.schedules import capital_schedule, allocate

    scope = dict(synthetic=True, year=2025, scope_confirmed=True, special_issues=[])
    capital = owners = None
    if p.get("confirm") and p["year"] == "2025" and p["jur"] == "US federal":
        if p.get("capital"):
            capital = capital_schedule(
                dict(
                    scope,
                    transactions=[
                        dict(
                            p["capital"],
                            id="FIC-ASSET",
                            ordinary_capital_asset_confirmed=True,
                            basis_confirmed=True,
                            no_adjustments_confirmed=True,
                        )
                    ],
                )
            )
        if (
            p.get("share")
            and p["entity"] in ("S corporation", "Partnership")
            and current[2] != None
        ):
            first = amt(p["share"])
            owners = allocate(
                dict(
                    scope,
                    entity=p["entity"].lower().replace(" ", "_"),
                    constant_verified_allocation=True,
                    agreement_and_allocations_verified=True,
                    owners={"FIC-A": first, "FIC-B": 100 - first},
                    items={"ordinary_income": current[2]},
                )
            )["rows"][0]["allocated"]
    return dict(
        capital=capital,
        owners=owners,
        before=a,
        after=b,
        prior=prior,
        have=sorted(have),
        base=scenario(a, p["entity"]),
        current=current,
        entities=[
            scenario(b, e)
            for e in [
                "C corporation",
                "Sole proprietor",
                "Partnership",
                "S corporation",
            ]
        ],
        plans=plans,
        issues=issues,
        gap=gap,
        score=max(0, 100 - sum(20 if i[4] == "Block" else 5 for i in issues)),
        etr=rnd(current[3] * 100 / b[22]) if current[3] != None and b[22] > 0 else None,
    )


def report(p, kind):
    import xlsxwriter, textwrap

    r = run(p)
    v = r["after"]
    c = r["current"]
    h = [
        "Entity",
        "Pretax",
        "Tax basis",
        "Regular tax",
        "SE tax",
        "Due / (excess)",
        "After regular tax",
    ]
    rows = {
        "Summary": [
            ["Project", p["name"]],
            ["Scope", p["year"], p["jur"], p["entity"]],
            ["Draft only", "Fictional records. Human review required."],
            ["Internal readiness", r["score"]],
            ["Assumptions", p["notes"]],
            [
                "Method",
                "Pretax + permanent + temporary. Regular corporate tax at 21% only within 2025 scope.",
            ],
            [
                "Limitations",
                "No state, owner income tax, NOL, special deductions or credits. Empty amounts are unavailable.",
            ],
            ["References", authority],
            [
                "SE method",
                "No wages. Apply Schedule SE lines 4a and 7 to 12 within the supported range.",
            ],
            ["Schedule SE", se_source],
        ],
        "Source data": [
            [
                "Source",
                "Label",
                "Original",
                "Amount",
                "Year",
                "Category",
                "Accepted",
                "Text",
            ]
        ]
        + [
            [
                i["ref"],
                i["label"],
                i.get("raw", ""),
                i["value"],
                i["year"],
                (
                    (names + totals)[i["cat"]]
                    if i["cat"] >= 0
                    else "Excluded" if i["cat"] == -2 else "Review"
                ),
                str(i["accepted"]),
                i.get("line", ""),
            ]
            for i in p["rows"]
        ],
        "Statements": [["Account", "Prior input", "Before", "Adjusted"]]
        + [
            [n, r["prior"][i], r["before"][i], v[i]]
            for i, n in enumerate(names + totals)
        ],
        "Trial balance": [["Closing account", "Debit", "Credit"]]
        + [
            [names[k], max(x, 0), max(-x, 0)]
            for k in range(8, 14)
            for x in [v[k] * (1 if k < 10 else -1)]
        ],
        "Journal": [
            [
                "Date",
                "Description",
                "Debit account",
                "Credit account",
                "Amount",
                "Treatment",
                "Reference",
                "Active",
            ]
        ]
        + [
            [
                j["date"],
                j["memo"],
                names[j["dr"]],
                names[j["cr"]],
                amt(j["debit"]),
                j["kind"],
                j["ref"],
                str(j["active"]),
            ]
            for j in p["entries"]
        ],
        "Adjustments": [
            ["Bridge", "USD"],
            ["Pretax", v[22]],
            ["Permanent", v[19]],
            ["Temporary", v[20]],
            ["Tax basis", c[2]],
        ],
        "Tax calculations": [h, r["base"], c],
        "Entity comparison": [h] + r["entities"],
        "Planning": [["Scenario"] + h] + r["plans"],
        "Findings": [["Source", "Issue", "Action", "Workspace", "Severity", "Amount"]]
        + r["issues"],
        "Review log": [["History"]] + [[x] for x in p["log"]],
    }
    rows["Tax calculations"][0] = ["Version"] + h
    rows["Tax calculations"][1] = ["Baseline"] + r["base"]
    rows["Tax calculations"][2] = ["Adjusted"] + c
    rows["Source notes"] = [["Header or note"]] + [
        [n] for n in p.get("sourceNotes", [])
    ]
    rows["Planning inputs"] = [
        [
            "Name",
            "Revenue delta",
            "Expense delta",
            "Book depreciation delta",
            "Temporary delta",
        ]
    ] + [[pl["name"]] + [amt(x) for x in pl["diff"]] for pl in p["plans"]]
    rows["Summary"] += [
        ["State notes", p.get("stateNote", "")],
        [
            "Review score",
            "100 less 20 per blocker and 5 per review item. Floor 0. Internal only.",
        ],
        ["Confirmed scope", str(p["confirm"])],
    ]
    if r["capital"]:
        rows["Capital schedule"] = [["Holding", "Basis", "Proceeds", "Gain"]] + [
            [x["holding"], D(x["basis"]), D(x["proceeds"]), D(x["gain"])]
            for x in r["capital"]["rows"]
        ]
    if r["owners"]:
        rows["Owner allocation"] = [["Owner", "Ordinary income"]] + list(
            r["owners"].items()
        )
    rows["Reviewer notes"]=[["Question or follow-up"]]+[[q] for q in p.get("reviewerNotes",[])]
    if p.get("taxTemplates"):
        rows["Separate templates"]=[["ID","Source","Field","Extracted","Reviewed","Use"]]+[
            [d["id"],v["location"],v["field"],v["original"],d["corrected"][i],"Review only"]
            for d in p["taxTemplates"] for i,v in enumerate(d["source"])]
    rows["Treatment log"]=[["Label","Decision","Source","Amount","Evidence"]]+[
        [i["label"],i.get("decision","Supplied"),i.get("origin",""),i["value"],i["ref"]]
        for i in p["rows"] if i.get("decision") or i["cat"] in (19,20)]
    if c[3] is not None:
        rows["Draft 1120"]=[["DRAFT - NOT FOR FILING","Regular tax only"],
            ["28 / 30",c[2]],["J 1a and 12 / 31",c[3]],["J 14 and 23 / 33",v[18] if c[5] is not None else None],
            ["35 due or (36 excess)",c[5]],["Review all omitted lines",authority]]
    rows["Version"]=[["DRAFT — EDUCATIONAL SIMULATION — NOT FOR FILING"],["Applied revision",revision(p)],["Rule set",ruleset["version"] if str(p["year"])=="2025" and p["jur"]=="US federal" else "Unsupported"],["Scenarios","Hypothetical only"],["Accounting method",p.get("method","Unconfirmed")]]
    rows["Calculation trail"]=[["Step","Method","Result","Rule","Status","Inputs"]]+[[s["name"],s["formula"],s["result"],s["rule"],s["status"],str(s["parents"])] for s in r['trace']['steps']]
    rows["Authority"]=[["ID","Basis","Scope","Source","Verification"]]+[[k,v['authority'],v['eligibility'],v['url'],v['verified'] or 'Research required'] for k,v in ruleset['rules'].items() if k in ('R11','R1120','R274M','R168','R162F','SE')]
    rows["Reviewer checklist"]=[["Required review","Status"],["Reconcile source and period","Check"],["Verify classification and support","Check"],["Compare taxes and payments","Check"],["Review omitted fields","Open"],["Balance gap",r['gap']]]+[[x[1],x[2]] for x in r["issues"]]
    if p.get('audit'):
        for key,title in [('unadjusted_tb','Imported TB'),('adjusted_tb','Accepted TB'),('adjustments','Accepted entries')]:
            data=p['audit']['report'][key]
            if data: rows[title]=[list(data[0])]+[[row[k] for k in data[0]] for row in data]
        rows['Import evidence']=[[a,b['category'],b['evidence']] for a,b in p['audit']['confirmation']['tax_account_mapping'].items()]
    for i in range(21):
        if i not in r["have"]:
            rows["Statements"][1+i][2]=None
            if not v[i]: rows["Statements"][1+i][3]=None
    for i in (19,20):
        if i not in r["have"]:rows["Adjustments"][i-17][1]=None
    if not {0,1,2}<=set(r["have"]):
        rows["Adjustments"][1][1]=None
        for name in ("Tax calculations","Entity comparison","Planning"):
            for record in rows[name][1:]: record[2 if name!="Entity comparison" else 1]=None
    if kind == "pdf":
        return pdf(rows)
    out = io.BytesIO()
    with xlsxwriter.Workbook(
        out, {"in_memory": True, "strings_to_urls": False, "strings_to_formulas": False}
    ) as w:
        head = w.add_format(
            {
                "bold": True,
                "bg_color": "#104C39",
                "font_color": "white",
                "valign": "vcenter",
            }
        )
        num = w.add_format({"num_format": "#,##0.00;[Red](#,##0.00);0.00"})
        for name, lines in rows.items():
            s = w.add_worksheet(name)
            s.freeze_panes(1, 1)
            s.set_column(0, 9, 25)
            s.set_column(0, 0, 38)
            s.set_row(0, 27)
            if name in ("Findings", "Summary"):
                s.set_column(1, 2, 60)
            for i, line in enumerate(lines):
                for j, x in enumerate(line):
                    s.write(
                        i, j, x, head if i == 0 else num if isinstance(x, D) else None
                    )
            if name == "Adjustments" and c[2] != None:
                s.write_formula("B5", "=SUM(B2:B4)", num, float(c[2]))
            if name == "Trial balance":
                s.write("A8", "Closing totals")
                for col in "BC":
                    s.write_formula(
                        col + "8",
                        f"=SUM({col}2:{col}7)",
                        num,
                        float(sum(x[1 if col == "B" else 2] for x in lines[1:])),
                    )
    return out.getvalue()


def pdf(rows):
    import textwrap

    def esc(s):
        return (
            s.replace("\\", "\\\\")
            .replace("(", "\\(")
            .replace(")", "\\)")
            .replace("\n", " ")
        )

    pages = []
    lines = []
    for section, data in rows.items():
        if len(lines) > 34:
            pages.append(lines)
            lines = []
        lines.append((section.upper(), True))
        for row in data:
            text = "   |   ".join(
                "—" if v == None else f"{v:,.2f}" if isinstance(v, D) else str(v)
                for v in row
            )
            for part in textwrap.wrap(text, 88):
                if len(lines) >= 40:
                    pages.append(lines)
                    lines = [(section.upper() + " / CONTINUED", True)]
                lines.append((part, False))
    pages.append(lines)
    obj = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Count {len(pages)} /Kids ["
        + " ".join(f"{4+2*i} 0 R" for i in range(len(pages)))
        + "] >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>",
    ]
    for i, lines in enumerate(pages):
        stream = "0.04 0.26 0.19 rg 0 724 612 68 re f 1 1 1 rg BT /F1 17 Tf 42 752 Td (TaxGuard AI   /   Analysis file) Tj ET\n"
        for n, (s, bold) in enumerate(lines):
            stream += (
                ("0 .34 .22" if bold else ".1 .16 .15")
                + f" rg BT /F1 {11 if bold else 9} Tf 42 {695-16*n} Td ({esc(s)}) Tj ET\n"
            )
        stream += f"BT /F1 9 Tf 42 32 Td (DRAFT — EDUCATIONAL SIMULATION — NOT FOR FILING                               {i+1} of {len(pages)}) Tj ET\n"
        obj.extend(
            [
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {5+2*i} 0 R >>",
                f"<< /Length {len(stream)} >>\nstream\n" + stream + "endstream",
            ]
        )
    out = b"%PDF-1.4\n"
    idx = []
    for i, s in enumerate(obj):
        idx.append(len(out))
        out += f"{i+1} 0 obj\n{s}\nendobj\n".encode("cp1252", "replace")
    return (
        out
        + (
            f"xref\n0 {len(obj)+1}\n0000000000 65535 f \n"
            + "".join(f"{n:010} 00000 n \n" for n in idx)
            + f"trailer\n<< /Size {len(obj)+1} /Root 1 0 R >>\nstartxref\n{len(out)}\n%%EOF"
        ).encode()
    )


def route(path, raw):
    if len(raw) > 6000000:
        raise ValueError("Project exceeds the local limit.")
    p = json.loads(raw)
    if path in ("/lab/course","/lab/load","/lab/transfer","/lab/rules","/lab/secure-run"):
        from exchange import ingest, transfer, package, check_private
        if path.endswith('/course'): return package()
        if path.endswith('/load'):return ingest(p)
        if path.endswith('/transfer'):return transfer(p['audit'],p['approvals'])
        if path.endswith('/rules'):return select(p['year'],p['jur'])
        check_private(p)
        return run(p)
    if path == "/lab/treatment":
        book=money(p["book"])
        k=p["kind"]
        if k not in (0,1,2): raise ValueError("Check treatment")
        tax=[rnd(book*D(policy["meal_fraction"])),D(0),money(p["tax"]) if k==2 else None][k]
        return dict(cat=20 if k==2 else 19,value=str(book-tax),tax=str(tax),rule=["IRC 274","IRC 162(f)","External depreciation"][k])
    if path == "/lab/import":
        return extract(p)
    if path == "/lab/run":
        return run(p)
    if path == "/lab/catalog":
        return [names, totals]
    if path == "/lab/xlsx" or path == "/lab/pdf":
        return report(p, path.split("/")[-1])
    raise ValueError("Unknown operation.")
