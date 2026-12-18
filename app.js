"use strict";
const $ = (id) => document.getElementById(id),
  make = (tag, text, cls) => {
    const n = document.createElement(tag);
    if (text !== undefined) n.textContent = String(text);
    if (cls) n.className = cls;
    return n;
  };
const money = (v) =>
    v === null || v === undefined
      ? "—"
      : Number(v).toLocaleString("en-US", {
          style: "currency",
          currency: "USD",
        }),
  title = (s) =>
    String(s)
      .replaceAll("_", " ")
      .replace(/^./, (x) => x.toUpperCase());
const key = "taxguard-demo-v1",
  sections = [
    ["Engagement", ["Overview", "Documents & intake"]],
    ["Preparation", ["Tax calculations", "Reconciliation", "Draft return"]],
    ["Review", ["Review findings", "Workpapers", "Client requests"]],
    ["Tools", ["AuditGuard", "Scenario comparison"]],
  ];
let state = {
    id: "FIC-V3-01",
    edits: {},
    format: "pdf",
    confirm: false,
    tab: "Overview",
    opened: false,
    ack: [],
    prepared: false,
  },
  data = null,
  result = null,
  catalog = [],
  seq = 0,
  busy = false;
function save() {} // Temporary cases only
function node(parent, tag, text, cls) {
  const n = make(tag, text, cls);
  parent.append(n);
  return n;
}
function panel(parent, heading, desc) {
  const p = node(parent, "section", undefined, "panel");
  node(p, "h2", heading);
  if (desc) node(p, "p", desc, "muted small");
  return p;
}
function table(parent, heads, rows, numeric = []) {
  const wrap = node(parent, "div", undefined, "table-wrap"),
    t = node(wrap, "table"),
    h = node(node(t, "thead"), "tr");
  heads.forEach((v, i) =>
    node(h, "th", v, numeric.includes(i) ? "num" : undefined),
  );
  const b = node(t, "tbody");
  for (const row of rows) {
    const tr = node(b, "tr");
    row.forEach((v, i) => {
      const td = node(
        tr,
        "td",
        undefined,
        numeric.includes(i) ? "num" : undefined,
      );
      if (v instanceof Node) td.append(v);
      else td.textContent = v ?? "—";
    });
  }
  return t;
}
function metrics(parent, items) {
  const m = node(parent, "div", undefined, "metrics");
  for (const [label, value] of items) {
    const a = node(m, "div", undefined, "metric");
    node(a, "span", label);
    node(a, "strong", value);
  }
  return m;
}
function note(text, kind = "") {
  $("notice").textContent = text;
  $("notice").className = "notice " + kind;
}
function action(parent, label, fn, cls = "secondary") {
  const b = node(parent, "button", label, cls);
  b.addEventListener("click", fn);
  return b;
}
const waitingRequests = new Map();
let rpcId=0;
let engineWorker;
function boot(){if(engineWorker)return;engineWorker = new Worker(new URL("engine-worker.js", location.href));

engineWorker.onmessage = ({ data: m }) => {
  const p = waitingRequests.get(m.id);
  if (!p) return;
  waitingRequests.delete(m.id);
  clearTimeout(p.timer);
  if (m.error) p.reject(Error(m.error));
  else
    p.resolve(
      new Response(m.buffer ?? m.json, {
        headers: {
          "Content-Type": m.buffer
            ? "application/octet-stream"
            : "application/json",
        },
      }),
    );
};
engineWorker.onerror = () => {
  for (const [id, p] of waitingRequests) {
    clearTimeout(p.timer);
    p.reject(Error("Browser Python runtime unavailable."));
  }
  waitingRequests.clear();
};
}
async function api(path, body) {
  boot();
  return new Promise((resolve, reject) => {
    const id = ++rpcId;
    const timer = setTimeout(() => {
      waitingRequests.delete(id);
      reject(
        Error(
          "Python runtime did not initialize. Check your connection and reload.",
        ),
      );
    }, 180000);
    waitingRequests.set(id, { resolve, reject, timer });
    engineWorker.postMessage({
      id,
      path,
      raw: body === undefined ? null : JSON.stringify(body),
    });
  });
}
function payload() {
  return {
    id: state.id,
    edits: state.edits,
    format: state.format,
    confirm: state.confirm,
  };
}
function invalidate() {
  seq++;
  busy = false;
  result = null;
  state.prepared = false;
  state.ack = [];
  const prior = document.querySelector("#extracted-preview");
  if (prior) prior.remove();
  $("adjusted")?.remove();
  save();
  note(
    "Inputs changed. Prepare a new draft to refresh all calculations.",
    "pending",
  );
  buttons();
}
function buttons() {
  $("run").disabled = busy || !data;
  $("xlsx").disabled = !result || busy;
  $("zip").disabled = !result || busy;
}
function navigate(tab) {
  state.tab = tab;
  save();
  render();
}
function openWorkspace() {
  state.opened = true;
  save();
  $("workspace").hidden = false;
  $("home").hidden = true;
  render();
  $("workspace").scrollIntoView({ block: "start" });
  if (!data) note("Loading Python and the fictional case files…");
}
async function loadCase(id, reset = true) {
  const request = ++seq;
  busy = true;
  result = null;
  data = null;
  const parked = (state.parked ??= {});
  if (reset && id !== state.id) {
    const { edits, notes, history, confirm, format, ack, prepared, tab } =
      state;
    parked[state.id] = {
      edits,
      notes,
      history,
      confirm,
      format,
      ack,
      prepared,
      tab,
    };
  }
  const restore = reset && id !== state.id && parked[id];
  state.id = id;
  $("view").replaceChildren();
  if (restore) {
    Object.assign(state, restore);
  } else if (reset) {
    delete parked[id];
    state.edits = {};
    state.notes = "";
    state.history = [];
    state.confirm = false;
    state.prepared = false;
    state.format = id === "FIC-V3-01" ? "pdf" : "structured";
    state.ack = [];
    state.tab = "Overview";
  }
  save();
  buttons();
  note("Loading fictional engagement…");
  try {
    const d = await (await api("/api/demo/" + encodeURIComponent(id))).json();
    if (request !== seq) return;
    data = d;
    $("caseSelect").value = id;
    $("caseLabel").textContent = id;
    render();
    note("Review the fictional inputs, then prepare a draft.", "pending");
  } catch (e) {
    if (request === seq) note(e.message, "error");
  } finally {
    if (request === seq) {
      busy = false;
      buttons();
      if (restore && state.prepared) await run();
    }
  }
}
async function run() {
  if (!data) return;
  if (
    Object.values(state.edits).some((v) => !/^\d{1,7}(?:\.\d{1,2})?$/.test(v))
  ) {
    navigate(state.id === "FIC-AG-01" ? "AuditGuard" : "Documents & intake");
    note(
      "Enter a fictional amount from 0 to 9,999,999.99 without commas.",
      "error",
    );
    document.querySelector("#view input:invalid")?.focus();
    return;
  }
  const invalid = document.querySelector("#view input:invalid");
  if (invalid) {
    invalid.reportValidity();
    return;
  }
  if (state.id === "FIC-AG-01" && !state.confirm) {
    navigate("AuditGuard");
    note(
      "Review the proposed entries and confirm the tax mappings before preparing this case.",
      "pending",
    );
    return;
  }
  const request = ++seq;
  busy = true;
  result = null;
  buttons();
  note("Running TaxGuard Python engine…");
  try {
    const r = await (await api("/api/prepare", payload())).json();
    if (request !== seq) return;
    result = r;
    state.prepared = true;
    save();
    note(
      r.status + " · Draft only; professional review required.",
      r.issues.length ? "pending" : "",
    );
    const focus = document.activeElement?.id;
    render();
    if (focus?.startsWith("edit-")) $(focus)?.focus({ preventScroll: true });
  } catch (e) {
    if (request === seq) {
      note(e.message, "error");
      render();
    }
  } finally {
    if (request === seq) {
      busy = false;
      buttons();
    }
  }
}
async function download(kind) {
  try {
    const id = state.id;
    const r = await api("/api/export/" + kind, payload()),
      url = URL.createObjectURL(await r.blob()),
      a = make("a");
    a.href = url;
    a.download = "taxguard-" + id + "." + kind;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch (e) {
    note(e.message, "error");
  }
}
function edit(parent, k, label, v) {
  const row = node(parent, "div", undefined, "field"),
    l = node(row, "label", label),
    inp = node(row, "input");
  inp.id = "edit-" + k;
  l.htmlFor = inp.id;
  inp.type = "text";
  inp.inputMode = "decimal";
  inp.maxLength = 10;
  inp.required = true;
  inp.pattern = "[0-9]{1,7}(\\.[0-9]{1,2})?";
  inp.onchange = () => {
    if (!inp.reportValidity()) return;
    (state.history ??= []).push([k, inp.value]);
    save();
    if (state.id !== "FIC-AG-01" || state.confirm) run();
  };
  inp.value = state.edits[k] ?? v;
  inp.addEventListener("input", () => {
    state.edits[k] = inp.value;
    invalidate();
  });
  return inp;
}
function calc() {
  return result?.calculation?.corporate_review || result?.calculation || {};
}
function waiting(parent) {
  if (!result) {
    const p = panel(
      parent,
      "No current draft",
      "Run the preparation engine after reviewing the fictional inputs.",
    );
    action(p, "Prepare draft", run, "primary");
    return true;
  }
  return false;
}
function render() {
  if (!$("workspace") || !data) return;
  const nav = $("tabs");
  nav.replaceChildren();
  for (const [group, tabs] of sections) {
    node(nav, "div", group, "nav-group");
    for (const t of tabs) {
      const b = action(nav, t, () => navigate(t), "tab");
      if (t === state.tab) {
        b.setAttribute("aria-current", "page");
        requestAnimationFrame(() => {
          if (nav.scrollWidth > nav.clientWidth)
            nav.scrollLeft = b.offsetLeft - nav.offsetLeft - 8;
        });
      }
    }
  }
  $("breadcrumb").textContent = "Workspace / " + state.id;
  $("context").textContent =
    "Tax year " + data.year + " · " + title(data.entity);
  $("pageTitle").textContent = state.tab;
  $("pageSub").textContent = data.scenario_description;
  $("caseLabel").textContent = state.id;
  const root = $("view");
  root.replaceChildren();
  const c = calc();
  if (state.tab === "Overview") {
    metrics(root, [
      ["Source documents", data.documents?.length ?? 0],
      ["Draft return lines", result ? result.return_lines.length : "—"],
      ["Open issues", result ? result.issues.length : "—"],
    ]);
    const p = panel(
      root,
      "Preparation checklist",
      "Complete the steps in order. Nothing in this workspace constitutes approval.",
    );
    for (const [label, status, tab] of [
      ["Review fictional source documents", "Available", "Documents & intake"],
      [
        "Run supported tax calculations",
        result ? "Calculated" : "Not run",
        "Tax calculations",
      ],
      [
        "Inspect draft return lines",
        result ? `${result.return_lines.length} lines` : "Pending",
        "Draft return",
      ],
      [
        "Review exceptions",
        result ? `${result.issues.length} issues` : "Pending",
        "Review findings",
      ],
      [
        "Download supporting workpapers",
        result ? "Available" : "Pending",
        "Workpapers",
      ],
    ]) {
      const row = node(p, "div", undefined, "step");
      action(row, label, () => navigate(tab), "text-button");
      node(
        row,
        "span",
        label.startsWith("Review fictional") &&
          !data.documents.length &&
          !data.corporate_record
          ? "Check sources"
          : status,
        "muted",
      );
    }
    const detail = panel(root, "Engagement scope", data.scenario_description);
    table(
      detail,
      ["Field", "Value"],
      [
        ["Taxpayer", title(data.entity)],
        ["Tax year", data.year],
        ["Filing status", data.filing_status ?? "Not applicable"],
        [
          "Document checklist",
          (data.expected_documents || []).join(", ") ||
            "No individual source documents",
        ],
        ["Data handling", "Fictional templates only"],
      ],
    );
  } else if (state.tab === "Documents & intake") {
    if (data.id === "FIC-AG-01") {
      const p = panel(
        root,
        "Accounting source",
        "Review the bundled AuditGuard report before confirming adjustments.",
      );
      action(p, "Open AuditGuard integration", () => navigate("AuditGuard"));
      return;
    }
    const grid = node(root, "div", undefined, "cols"),
      a = panel(
        grid,
        "Source document register",
        "Bundled examples are immutable. Edits create a fictional working copy.",
      ),
      b = panel(
        grid,
        "Fictional input review",
        "Values are not real taxpayer information. Preparing a new draft confirms the edited example amounts.",
      );
    if (data.documents.length)
      table(
        a,
        ["Reference", "Type", "Tax year"],
        data.documents.map((d) => [d.id, d.type, d.year]),
      );
    else
      node(
        a,
        "p",
        "No individual source documents. This engagement may use corporate accounting records.",
        "muted",
      );
    if (data.id === "FIC-V3-01") {
      const row = node(a, "div", undefined, "inline");
      const label = node(row, "label", "Parse bundled template");
      label.htmlFor = "fmt";
      const sel = node(row, "select");
      sel.id = "fmt";
      for (const f of ["pdf", "txt", "json", "csv", "xlsx", "structured"]) {
        const opt = node(sel, "option", f.toUpperCase());
        opt.value = f;
      }
      sel.value = state.format;
      sel.addEventListener("change", () => {
        state.format = sel.value;
        invalidate();
      });
    }
    for (const [i, d] of data.documents.entries()) {
      node(b, "h3", d.id + " · " + d.type);
      for (const [k, v] of Object.entries(d)) {
        if (
          [
            "wages",
            "withholding",
            "social_security_wages",
            "interest",
            "ordinary_dividends",
            "qualified_dividends",
            "receipts",
            "expenses",
            "payments",
          ].includes(k)
        )
          edit(b, i + "." + k, title(k), v);
      }
    }
    if (data.corporate_record) {
      table(
        b,
        ["Account", "Type", "Amount"],
        data.corporate_record.items.map((x) => [
          x.category,
          x.kind,
          money(x.amount),
        ]),
        [2],
      );
      edit(
        b,
        "estimated_payments",
        "Estimated payments",
        data.corporate_record.estimated_payments,
      );
    }
    if (data.expected_documents?.length)
      node(
        a,
        "p",
        "Expected documents · " + data.expected_documents.join(", "),
        "small",
      );
    if (result) {
      const p = panel(
        root,
        "Extracted field provenance",
        "The parser and source index are generated by the actual TaxGuard engine.",
      );
      p.id = "extracted-preview";
      if (result.document_register.length)
        table(
          p,
          ["Document", "Type", "Validation"],
          result.document_register.map((d) => [d.id, d.type, d.status]),
        );
      for (const i of result.issues)
        node(p, "p", i.code + " · " + i.detail, "warning");
      if (state.history?.length)
        table(
          p,
          ["Revision", "Field", "Entered value"],
          state.history.map(([k, v], i) => [i + 1, k, money(v)]),
          [2],
        );
      table(
        p,
        ["Source", "Field", "Box / location", "Amount", "Method"],
        result.source_index.map((x) => [
          x.document,
          x.field,
          x.box ?? x.location,
          money(x.amount),
          x.method,
        ]),
        [3],
      );
      if (result.demo_edits?.length)
        table(
          p,
          ["Edited field", "Original", "Working value"],
          result.demo_edits.map((x) => [x.field, x.original, x.new]),
          [1, 2],
        );
    }
  } else if (state.tab === "Tax calculations") {
    if (waiting(root)) return;
    const vals = Object.entries(c).filter(
      ([k, v]) => typeof v === "string" && /^[-\d.]+$/.test(v),
    );
    if (!vals.length) {
      panel(
        root,
        "No supported calculation",
        "This engagement needs clarification or additional research.",
      );
      return;
    }
    metrics(root, [
      ["Taxable income", money(c.taxable_income)],
      ["Regular tax (supported)", money(c.regular_tax_table ?? c.regular_tax)],
      ["Payments", money(c.payments ?? c.estimated_payments)],
    ]);
    const p = panel(
      root,
      "Calculation schedule",
      "Bracket estimates are not IRS tax-table amounts. All figures are preliminary.",
    );
    if (c.schedule_c_profit != null)
      node(
        p,
        "p",
        "Provisional Schedule C and self-employment amounts only. Full individual tax is outside this case.",
        "small",
      );
    if (c.standard_deduction != null)
      node(
        p,
        "p",
        "Taxable income uses adjusted gross income less the supported standard deduction, floored at zero. A blank table tax means no verified amount is available.",
        "small",
      );
    if (c.book_income != null)
      node(
        p,
        "p",
        "Book income plus permanent and temporary adjustments gives taxable income. Regular corporate tax less estimated payments gives the preliminary balance.",
        "small",
      );
    table(
      p,
      ["Calculation", "Amount"],
      vals.map(([k,v])=>{
        const b=make("button",title(k)+" ↗","text-button");
        b.onclick=()=>{
          const box=$("explanation");box.replaceChildren();
          node(box,"h2",title(k)+" · "+money(v));
          node(box,"p",state.id+" · 2025 · Calculated · Requires professional review");
          const corp=!!result.calculation.corporate_review;
          const rule=corp?(k.includes("tax")?"R11":"R1120"):k.includes("table")?"IND2025-TABLE":k.includes("estimate")?"BRACKETS":k.includes("payment")?"IND2025-PAYMENTS":k.includes("schedule_c")?"C":k.includes("self_employment")?"SE":"IND2025";
          const explanation={taxable_income:corp?"Book income + permanent + temporary differences":"Ordinary AGI less eligible standard deduction, floored at zero",regular_tax:"Supported taxable income × 21%",regular_tax_table:"Select the verified row for taxable income and filing status",agi:"Sum wages, taxable interest and ordinary dividends",payments:"Withholding plus estimated payments",balance_due:"Supported tax less payments",schedule_c_profit:"Receipts less confirmed expenses"};
          node(box,"p",explanation[k]||"Review the applicable method and inputs below.");
          showRule(box,rule);
          table(box,["Related field","Amount"],vals.map(([f,n])=>[title(f),money(n)]));
          if(result.source_index.length)table(box,["Source","Location","Field","Amount"],result.source_index.map(x=>[x.document,x.location||x.box,x.field,money(x.amount)]));
          for(const item of c.lines||[])node(box,"p",item.id+" · "+item.category+" · "+item.book+" → "+item.tax+" · "+item.evidence);
          $("inspector").showModal();
        };
        return [b,money(v)]
      }),
      [1],
    );
  } else if (state.tab === "Reconciliation") {
    if (waiting(root)) return;
    if (!result.calculation.corporate_review || c.taxable_income == null) {
      panel(
        root,
        "Corporate reconciliation not applicable",
        "Select a C corporation or AuditGuard example to explore book-to-tax adjustments.",
      );
      return;
    }
    metrics(root, [
      ["Book income", money(c.book_income)],
      ["Taxable income", money(c.taxable_income)],
      ["Regular federal tax", money(c.regular_tax)],
    ]);
    const p = panel(
      root,
      "Book-to-tax bridge",
      "Permanent and temporary differences are shown exactly as returned by the engine.",
    );
    waterfall(p, [
      Number(c.book_income),
      Number(c.permanent),
      Number(c.temporary),
      Number(c.taxable_income),
    ]);
    table(
      p,
      ["Component", "Amount"],
      [
        ["Book income", money(c.book_income)],
        ["Permanent differences", money(c.permanent)],
        ["Temporary differences", money(c.temporary)],
        ["Taxable income", money(c.taxable_income)],
        ["Estimated payments", money(c.estimated_payments)],
        ["Preliminary balance due", money(c.balance_due)],
      ],
      [1],
    );
    ledger(root, c);
  } else if (state.tab === "Draft return") {
    if (waiting(root)) return;
    const p = panel(
      root,
      "Draft return-line worksheet",
      "DRAFT — EDUCATIONAL SIMULATION — NOT FOR FILING. Select a line to inspect its dependency trail.",
    );
    if (!result.return_lines.length) {
      node(p, "p", "No supported draft lines for this engagement.", "warning");
      return;
    }
    const trace = node(
      p,
      "div",
      "Select a return line to view its sources.",
      "trace",
    );
    const rows = result.return_lines.map((x) => {
      const b = make("button", x.form + ":" + x.line, "text-button");
      b.onclick = () => {
        trace.replaceChildren();
        node(trace, "strong", x.form + ":" + x.line + " · " + money(x.amount));
        node(
          trace,
          "p",
          "Source references: " + [...new Set(x.source)].join(", "),
        );
        node(trace, "p", "Dependencies: " + x.dependencies.join(" → "));
        showRule(trace,x.rule);
        node(trace, "p", "Rule: " + x.rule + " · Workpaper: " + x.workpaper);
        const l = node(trace, "a", "Official IRS instructions →");
        l.href = x.authority;
        l.target = "_blank";
        l.rel = "noopener noreferrer";
        node(trace, "p", "Status: " + x.status, "muted");
      };
      return [b, money(x.amount), x.rule, x.status];
    });
    table(p, ["Form / line", "Amount", "Rule", "Review"], rows, [1]);
  } else if (state.tab === "Review findings") {
    if (waiting(root)) return;
    const p = panel(
      root,
      "Open findings",
      "Acknowledgment is an educational review note, not professional clearance.",
    );
    if (result.issues.length) {
      for (const [i, x] of result.issues.entries()) {
        const row = node(p, "div", undefined, "step");
        const detail = node(row, "div");
        node(detail, "strong", x.code);
        node(detail, "p", x.detail, "small");
        const b = action(
          row,
          state.ack.includes(i) ? "Acknowledged" : "Acknowledge",
          () => {
            if (!state.ack.includes(i)) state.ack.push(i);
            save();
            render();
          },
        );
        b.disabled = state.ack.includes(i);
      }
    } else
      node(
        p,
        "p",
        "No blocking findings returned for the supported scope. Human review remains pending.",
        "muted",
      );
    reviewer(root);
    const q = panel(root, "Independent calculation checks");
    table(
      q,
      ["Check", "Result"],
      result.review_checks.map((x) => [
        x.check,
        make(
          "span",
          x.pass ? "Passed" : "Failed",
          x.pass ? "passed" : "failed",
        ),
      ]),
    );
    const lim = panel(root, "Limitations");
    for (const l of result.limitations) node(lim, "p", l, "small muted");
  } else if (state.tab === "Workpapers") {
    if (waiting(root)) return;
    const p = panel(
      root,
      "Engagement package",
      "Exports are generated from the current fictional inputs by the existing Python workpaper generator.",
    );
    const a = node(p, "div", undefined, "actions");
    action(a, "Download Excel workbook", () => download("xlsx"), "primary");
    action(a, "Download ZIP package", () => download("zip"));
    table(
      p,
      ["Workpaper", "Preview"],
      [
        ["Engagement", result.status],
        ["Document register", result.document_register.length + " rows"],
        ["Source index", result.source_index.length + " rows"],
        ["Draft return lines", result.return_lines.length + " rows"],
        ["Independent review", result.review_checks.length + " checks"],
        ["Client requests", result.client_questions.length + " questions"],
      ],
    );
    const q = panel(root, "Return-line preview");
    table(
      q,
      ["Form / line", "Amount", "Workpaper"],
      result.return_lines.map((x) => [
        x.form + ":" + x.line,
        money(x.amount),
        x.workpaper,
      ]),
      [1],
    );
  } else if (state.tab === "Client requests") {
    if (waiting(root)) return;
    const p = panel(
      root,
      "Draft clarification request",
      "No emails are sent. This text refers only to the fictional engagement.",
    );
    const draft = [
      "Subject: " + state.id + " — preparation questions",
      "",
      "Please review the following items before the draft is prepared for human review:",
      ...(result.client_questions.length
        ? result.client_questions
        : ["Confirm completeness and review all omitted fields."]
      ).map((x) => "- " + x),
      "",
      "Thank you.",
    ].join("\n");
    node(p, "pre", draft);
    action(p, "Copy draft", async () => {
      try {
        await navigator.clipboard.writeText(draft);
        note("Draft copied. No message sent.");
      } catch {
        note("Clipboard unavailable; select the text to copy.", "pending");
      }
    });
  } else if (state.tab === "AuditGuard") {
    const p = panel(
      root,
      "AuditGuard interchange",
      "The original accounting report is separate from tax treatment. Explicit confirmation is required.",
    );
    if (data.id !== "FIC-AG-01") {
      action(
        p,
        "Load the integrated company",
        () => loadCase("FIC-AG-01").then(() => navigate("AuditGuard")),
        "primary",
      );
      return;
    }
    table(
      p,
      ["Original account", "Debit", "Credit"],
      data.original_tb.map((r) => [r.account, money(r.debit), money(r.credit)]),
      [1, 2],
    );
    table(
      p,
      ["Adjustment", "Account", "Debit", "Credit"],
      data.adjustments.map((x) => [
        x.id,
        x.account,
        money(x.debit),
        money(x.credit),
      ]),
      [2, 3],
    );
    const q = panel(root, "Tax treatment confirmation");
    table(
      q,
      ["Account", "Category", "Separate evidence"],
      Object.entries(data.tax_mapping).map(([k, v]) => [
        k,
        v.category,
        v.evidence,
      ]),
    );
    const row = node(q, "div", undefined, "checkbox"),
      box = node(row, "input");
    box.type = "checkbox";
    box.id = "confirm";
    box.checked = state.confirm;
    const l = node(
      row,
      "label",
      "Confirm all proposed fictional adjustments and the separately stipulated tax mappings for this exercise.",
    );
    l.htmlFor = "confirm";
    box.onchange = () => {
      state.confirm = box.checked;
      invalidate();
    };
    edit(
      q,
      "estimated_payments",
      "Estimated payments",
      data.estimated_payments,
    );
    action(q, "Run integration", run, "primary");
    if (result?.integration) {
      const x = panel(root, "Confirmed adjusted trial balance");
      x.id = "adjusted";
      table(
        x,
        ["Account", "Debit", "Credit"],
        result.integration.confirmed_adjusted_trial_balance.map((r) => [
          r.account,
          money(r.debit),
          money(r.credit),
        ]),
        [1, 2],
      );
      action(x, "View tax reconciliation", () => navigate("Reconciliation"));
    }
  } else if (state.tab === "Scenario comparison") {
    const p = panel(
      root,
      "Compare original and working amounts",
      "Uses the same engine twice; unsupported tax-table bands remain unpopulated. No recommendation is made.",
    );
    action(
      p,
      "Run comparison",
      async () => {
        try {
          const base = await (
              await api("/api/prepare", {
                id: state.id,
                edits: {},
                format: state.format,
                confirm: state.confirm,
              })
            ).json(),
            changed = await (await api("/api/prepare", payload())).json();
          const a = base.calculation.corporate_review || base.calculation,
            b = changed.calculation.corporate_review || changed.calculation;
          const vals = [
            "taxable_income",
            "regular_tax_table",
            "regular_tax",
            "regular_tax_estimate",
            "payments",
            "estimated_payments",
          ];
          const old = $("comparison");
          if (old) old.remove();
          const q = node(p, "div");
          q.id = "comparison";
          table(
            q,
            ["Calculation", "Original", "Working", "Difference"],
            vals
              .filter((k) => a[k] != null || b[k] != null)
              .map((k) => [
                title(k),
                money(a[k]),
                money(b[k]),
                a[k] != null && b[k] != null
                  ? money(Number(b[k]) - Number(a[k]))
                  : "—",
              ]),
            [1, 2, 3],
          );
          if (changed.issues.length) node(q, "p", changed.status, "warning");
        } catch (e) {
          note(e.message, "error");
        }
      },
      "primary",
    );
    action(p, "Edit fictional inputs", () =>
      navigate(data.id === "FIC-AG-01" ? "AuditGuard" : "Documents & intake"),
    );
  }
  buttons();
}
function waterfall(parent, v) {
  const ns = "http://www.w3.org/2000/svg",
    svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 720 230");
  svg.setAttribute("class", "chart");
  svg.setAttribute("role", "img");
  svg.setAttribute(
    "aria-label",
    "Book income plus permanent and temporary differences equals taxable income",
  );
  const add = (tag, attrs, txt) => {
    const n = document.createElementNS(ns, tag);
    for (const [k, w] of Object.entries(attrs)) n.setAttribute(k, w);
    if (txt) n.textContent = txt;
    svg.append(n);
    return n;
  };
  const starts = [0, v[0], v[0] + v[1], 0],
    ends = [v[0], v[0] + v[1], v[0] + v[1] + v[2], v[3]],
    min = Math.min(0, ...starts, ...ends),
    max = Math.max(1, ...starts, ...ends),
    y = (a) => 184 - ((a - min) / (max - min)) * 142;
  add("line", { x1: 25, y1: y(0), x2: 695, y2: y(0), stroke: "#d9dfd9" });
  ["Book income", "Permanent", "Temporary", "Taxable income"].forEach(
    (l, i) => {
      const x = 60 + i * 170,
        h = Math.abs(y(starts[i]) - y(ends[i]));
      add("rect", {
        x,
        y: Math.min(y(starts[i]), y(ends[i])) - (h < 1 ? 1 : 0),
        width: 92,
        height: Math.max(h, 2),
        fill:
          i === 3
            ? "#285742"
            : i === 0
              ? "#69766b"
              : v[i] < 0
                ? "#a27842"
                : "#819e89",
      });
      add(
        "text",
        {
          x: x + 46,
          y: Math.max(18, Math.min(y(starts[i]), y(ends[i])) - 10),
          "text-anchor": "middle",
          "font-size": 13,
          fill: "#202622",
        },
        money(v[i]),
      );
      add(
        "text",
        {
          x: x + 46,
          y: 213,
          "text-anchor": "middle",
          "font-size": 13,
          fill: "#656e68",
        },
        l,
      );
      if (i < 3)
        add("line", {
          x1: x + 92,
          y1: y(ends[i]),
          x2: x + 170,
          y2: y(ends[i]),
          stroke: "#9ca89e",
          "stroke-dasharray": "3 4",
        });
    },
  );
  parent.append(svg);
}
function engrave() {
  for (let i = 0; i < 58; i++) {
    const curve = document.createElementNS(
      "http://www.w3.org/2000/svg",
      "path",
    );
    curve.setAttribute(
      "d",
      `M 164 190 C ${350 + i * 3} ${220 - i * 4} ${300 + i * 3} ${-160 + i * 7} 550 ${40 - i * 2}`,
    );
    curve.setAttribute("stroke", "#92c9a0");
    curve.setAttribute("opacity", ".63");
    curve.setAttribute("stroke-width", ".72");
    curve.setAttribute("fill", "none");
    $("engraving").append(curve);
  }
}

async function visit(id, tab) {
  if (state.id !== id) await loadCase(id);
  if (!data || data.id !== id) return;
  navigate(tab);
  openWorkspace();
  if (id !== "FIC-AG-01" && !result) await run();
}
function cases(all = false) {
  const p = $("samples");
  p.replaceChildren();
  $("count").textContent = catalog.length + " fictional engagements";
  for (const item of all
    ? catalog
    : ["FIC-V3-01", "FIC-ENG-19", "FIC-AG-01"].map((id) =>
        catalog.find((e) => e.id === id),
      )) {
    const corp = item.entity === "domestic_c_corp",
      ag = item.id === "FIC-AG-01";
    const row = action(
      p,
      "",
      () =>
        visit(
          item.id,
          ag ? "AuditGuard" : corp ? "Reconciliation" : "Documents & intake",
        ),
      "case",
    );
    node(row, "code", item.id);
    node(
      row,
      "div",
      {
        "FIC-V3-01": "W-2 wages and withholding",
        "FIC-ENG-19": "Equipment depreciation and book-to-tax differences",
        "FIC-AG-01": "AuditGuard trial balance and tax mappings",
      }[item.id] || item.description,
    );
    node(row, "span", corp ? "C corporation" : title(item.entity));
    node(row, "b", "→");
  }
  $("allCases").textContent = all
    ? "Show featured cases ↑"
    : "Show all engagements ↓";
  $("allCases").onclick = () => {
    cases(!all);
    $("cases").scrollIntoView();
  };
}
function ledger(parent, c) {
  const detail = panel(
    parent,
    "Adjustment detail",
    "Choose an account to inspect its evidence and rule.",
  );
  const trace = node(detail, "div", undefined, "trace");
  table(
    detail,
    ["Account", "Book", "Tax", "Difference", "Adjustment"],
    c.lines.map((x) => {
      const b = make("button", x.id, "text-button");
      b.onclick = () => {
        trace.textContent = [
          x.category,
          x.kind,
          x.evidence,
          "Rule " + x.rule,
          "Adjustment " + money(x.adjustment),
          "Pending human review",
        ].join(" · ");
      };
      return [
        b,
        money(x.book),
        money(x.tax),
        x.difference,
        money(x.adjustment),
      ];
    }),
    [1, 2, 4],
  );
}
function reviewer(root) {
  const p = panel(
    root,
    "Reviewer handoff",
    "Fictional notes stay in this browser. Acknowledgment does not approve a return.",
  );
  const l = node(p, "label", "Reviewer notes");
  l.htmlFor = "notes";
  const n = node(p, "textarea");
  n.rows = 4;
  n.maxLength = 1500;
  n.id = "notes";
  n.value = state.notes || "";
  n.oninput = () => {
    state.notes = n.value;
    save();
  };
  action(p, "Download handoff", () => {
    const a = make("a");
    a.download = state.id + "-handoff.txt";
    a.href = URL.createObjectURL(
      new Blob(
        [
          "DRAFT — EDUCATIONAL SIMULATION — NOT FOR FILING.\n",
          state.id,
          "\n",
          result.status,
          "\n",
          n.value,
          "\n",
          JSON.stringify(
            {
              issues: result.issues,
              acknowledged: state.ack.map((i) => result.issues[i]?.code),
              questions: result.client_questions,
              lines: result.return_lines,
              history: state.history,
            },
            null,
            2,
          ),
        ],
        { type: "text/plain" },
      ),
    );
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  });
}
async function init() {
  try {
    catalog = await (await api("/api/demos")).json();
    cases();
    for (const e of catalog) {
      const o = node($("caseSelect"), "option", e.id + " · " + e.description);
      o.value = e.id;
    }
    if (!catalog.some((x) => x.id === state.id)) {
      state.id = "FIC-V3-01";
      state.edits = {};
      state.format = "pdf";
    }
    await loadCase(state.id, false);
    if (state.opened) {
      openWorkspace();
      if (state.prepared) await run();
    }
    const preview = await (
      await api("/api/prepare", { id: "FIC-V3-01", edits: {}, format: "pdf" })
    ).json();
    const p = $("homePreview");
    p.replaceChildren();
    for (const x of preview.source_index) {
      const row = node(p, "div", undefined, "entry"),
        label = node(row, "span");
      node(label, "i", String(x.box).padStart(2, "0"));
      label.append(title(x.field));
      node(row, "b", money(x.amount));
    }
    $("traceHome").disabled = false;
    $("traceHome").onclick = async () => {
      await visit("FIC-V3-01", "Draft return");
      document.querySelector("#view .text-button")?.click();
    };
    $("runtime").textContent = "Fictional data only  ·  No account needed";
    const r = await (await api("/api/methodology/rules")).json();
    const lines = (r.authority + "\n\n" + r.scope).split("\n");
    $("findRule").oninput = () => {
      $("rules").textContent =
        lines
          .filter((l) =>
            l.toLowerCase().includes($("findRule").value.toLowerCase()),
          )
          .join("\n") || "No matching references.";
    };
    $("findRule").oninput();
  } catch (e) {
    note(e.message, "error");
    $("runtime").textContent = "Could not start the demo. Reload to retry.";
    $("homePreview").textContent = e.message;
  }
}
$("launch").onclick = () =>
  !data
    ? openWorkspace()
    : visit(
        state.id,
        state.tab === "Overview" && state.id === "FIC-V3-01"
          ? "Documents & intake"
          : state.tab,
      );
$("library").onclick = () => document.querySelector(".wordmark").click();
$("launchTop").onclick = openWorkspace;
document.querySelector(".wordmark").onclick = () => {
  state.opened = false;
  save();
  $("workspace").hidden = true;
  $("home").hidden = false;
};
$("caseSelect").onchange = () => loadCase($("caseSelect").value);
$("reset").onclick = () => {
  if (confirm("Discard local changes to this case?")) loadCase(state.id);
};
$("run").onclick = run;
$("xlsx").onclick = () => download("xlsx");
$("zip").onclick = () => download("zip");
let bootPromise;
function loadEngagements(){return bootPromise??=init()}

let ruleCache;
async function showRule(parent,id){
  const box=node(parent,'details');
  node(box,'summary',id+' · 2025 federal rule');
  try{
    ruleCache??=api('/lab/rules',{year:2025,jur:'US federal'}).then(res=>res.json());
    const v=(await ruleCache).rules[id];
    if(!v){node(box,'p','Requires professional review. See the source register for this legacy line.');return}
    for(const key of ['entity','inputs','method','limits','eligibility','unsupported','review','verified'])
      node(box,'p',title(key)+' · '+(typeof v[key]==='object'&&v[key]?JSON.stringify(v[key]):v[key]||'Partial validation. Research required.'));
    if(/^https:\/\//.test(v.url)){const a=node(box,'a',v.authority+' ↗');a.href=v.url;a.target='_blank';a.rel='noopener'}
  }catch(e){node(box,'p','Rule unavailable. Review required.')}
}
