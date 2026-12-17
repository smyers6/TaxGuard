(() => {
  const views = [
    "Overview",
    "Sources",
    "Financial statements",
    "Trial balance",
    "Journal entries",
    "Tax analysis",
    "Entity comparison",
    "Tax planning",
    "Compliance review",
    "State tax analysis",
    "Tax research",
    "Workpapers",
    "Reports",
    "Saved projects",
    "Settings",
  ];
  const types = [
    "C corporation",
    "Sole proprietor",
    "S corporation",
    "Partnership",
    "LLC · C election",
    "LLC · disregarded",
  ];
  const root = $("bodyLab"),
    msg = (s, err = false) => {
      $("feedback").textContent = s;
      $("feedback").className = err ? "error" : "";
    };
  let pending = false;
  root.addEventListener("input", (e) => {
    if (
      ["Financial statements", "Trial balance", "Settings", "Sources"].includes(
        page,
      ) &&
      e.target.type !== "file"
    ) {
      pending = true;
      msg(
        "Unsaved fields. Apply this section before saving or switching views.",
      );
    }
  });
  let names,
    totals,
    p,
    r,
    demo,
    page = "Overview",
    serial = 0,
    stage = 0,
    stored = {};
  const call = async (path, x) => (await api("/lab/" + path, x)).json();
  const fresh = () => ({
    name: "Untitled company",
    year: "2025",
    jur: "US federal",
    entity: types[0],
    confirm: false,
    notes: "",
    entries: [],
    plans: [],
    rows: [],
    log: [],
    review: [],
    sourceNotes: [],
  });
  const manual = (cat, value, year = "2025", label = names[cat]) => ({
    cat,
    label,
    ref: "Manual · " + label,
    year,
    value: String(value),
    accepted: true,
  });
  function sample() {
    const a = fresh();
    a.name = "Northline Supply";
    a.confirm = true;
    a.notes =
      "Synthetic accrual company. Permanent addback from the sample expense ledger. Timing difference supplied by the depreciation schedule. No special deductions or credits.";
    a.rows = [
      480000, 210000, 135000, 15000, 0, 0, 0, 24000, 180000, 120000, 70000,
      50000, 90000, 90000, 30000, 80000, -25000, -15000, 20000, 4000, -10000,
    ].map((v, i) => ({
      ...manual(i, v),
      ref: "Ledger · B" + (i + 2),
      key: i + "2025",
      raw: String(v),
    }));
    a.plans.push({
      name: "Additional operating costs",
      entity: a.entity,
      diff: ["0", "10000", "0", "0"],
    });
    return a;
  }
  const fmt = (x) => (x == null ? "—" : money(x));
  const row = (parent = root) => node(parent, "div", undefined, "actions");
  const link = (el, t, fn) => action(el, t, fn, "text-button");
  function input(el, label, val = "", options = null, type = "text") {
    const box = node(el, "label", label, "control"),
      f = node(box, options ? "select" : "input");
    f.setAttribute("aria-label", label);
    const tips = {
      "Timing change":
        "Signed difference between tax and book recognition for the period.",
      "Permanent difference":
        "Signed adjustment that does not reverse in another period.",
      "Temporary difference":
        "Signed adjustment expected to reverse in a later period.",
      "Book depreciation change":
        "Change in the book expense. Also enter a timing change when tax treatment differs.",
      Evidence: "Use a synthetic workpaper identifier or document reference.",
    };
    if (tips[label]) f.title = tips[label];
    if (options)
      for (const o of options) {
        const n = node(f, "option", Array.isArray(o) ? o[1] : o);
        n.value = Array.isArray(o) ? o[0] : o;
      }
    else f.type = type;
    if (type === "checkbox") f.checked = !!val;
    else f.value = val;
    return f;
  }
  const check = (el, t, v) => input(el, t, v, null, "checkbox");
  function chunk(t, sub) {
    return panel(root, t, sub);
  }
  function to(v) {
    if (pending && !confirm("Discard unapplied fields and change views?"))
      return;
    pending = false;
    page = v;
    paint();
    $("screen").focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }
  function getStore() {
    try {
      stored = JSON.parse(localStorage.getItem("tg-projects") || "{}");
    } catch {
      msg("Local storage is unavailable.", true);
    }
  }
  function persist() {
    try {
      localStorage.setItem("tg-projects", JSON.stringify(stored));
      return true;
    } catch {
      msg(
        "Storage full or unavailable. Export the report before closing.",
        true,
      );
      return false;
    }
  }
  function saveProject() {
    if (pending)
      return msg(
        "Apply the edited fields before saving. Only applied values are stored.",
        true,
      );
    getStore();
    p.id ??= crypto.randomUUID();
    stored[p.id] = p;
    if (persist())
      msg("Saved in this browser. Anyone with this profile can reopen it.");
  }
  async function apply(x, where = page, log = "") {
    const i = ++serial;
    msg("Checking records…");
    try {
      const output = await call("run", x);
      if (i !== serial) return;
      if (log) {
        x.log.push(log);
        x.review = [];
      }
      p = x;
      r = output;
      pending = false;
      to(where);
    } catch (e) {
      msg(e.message, true);
    }
  }
  function edit(fn, where, log) {
    const next = structuredClone(p);
    fn(next);
    return apply(next, where, log);
  }
  function paint() {
    const id = views.indexOf(page);
    $("screen").textContent = page;
    document.title = page + " | TaxGuard AI";
    $("projectName").textContent =
      p.name + "   /   " + p.entity + "   /   " + p.year;
    msg(
      r.current[2] == null
        ? "Estimate withheld. Open Compliance review to resolve blocking items."
        : "Educational draft · US federal only · Amounts in USD · Human review required",
    );
    root.replaceChildren();
    const nav = $("modes");
    nav.replaceChildren();
    views.forEach((v, i) => {
      if ([0, 5, 8, 11].includes(i))
        node(
          nav,
          "div",
          { 0: "Records", 5: "Analysis", 8: "Review", 11: "Delivery" }[i],
          "nav-group",
        );
      const b = action(nav, v, () => to(v), "tab");
      if (id === i) {
        b.setAttribute("aria-current", "page");
        requestAnimationFrame(() => {
          nav.scrollLeft = b.offsetLeft - 12;
        });
      }
    });
    [
      overview,
      sources,
      statements,
      trial,
      journal,
      bridge,
      entities,
      planning,
      review,
      states,
      research,
      workpapers,
      reports,
      projects,
      settings,
    ][id]();
  }
  function overview() {
    const x = chunk(
      "Start with a financial record",
      "Use fictional records only. Imported projects stay in memory until you save them.",
    );
    const a = row(x);
    action(a, "New company", () => apply(fresh(), "Sources"));
    action(a, "Import file", () => to("Sources"), "primary");
    action(a, "Manual entry", () => to("Financial statements"));
    action(a, "Trial balance", () => to("Trial balance"));
    action(a, "Sample company", () => apply(sample()));
    action(a, "Open saved", () => to("Saved projects"));
    metrics(root, [
      ["Book pretax income", r.have.length ? fmt(r.after[22]) : "—"],
      ["Estimated taxable income", fmt(r.current[2])],
      ["Regular corporate tax", fmt(r.current[3])],
    ]);
    const z = chunk(
      "Review readiness",
      "Internal checklist only. Each blocker deducts 20 points and each review item deducts 5, down to zero.",
    );
    node(z, "h3", r.score + " / 100   ·   " + r.issues.length + " findings");
    const meter = node(z, "progress");
    meter.max = 100;
    meter.value = r.score;
    meter.setAttribute("aria-label", "Readiness");
    table(
      z,
      ["Measure", "Result"],
      [
        ["Closing balance gap", fmt(r.gap)],
        ["Effective regular tax rate", r.etr == null ? "—" : r.etr + "%"],
        ["Active entries", p.entries.filter((j) => j.active).length],
        ["Planning alternatives", p.plans.length],
      ],
      [1],
    );
    const b = row(z);
    action(b, "Review findings", () => to("Compliance review"));
    action(b, "Compare scenarios", () => to("Tax planning"));
    action(b, "Check assumptions", () => to("Settings"));
  }
  function sources() {
    const a = chunk(
      "Import a statement or transactions",
      "Fictional CSV, XLSX or text PDF up to 3 MB. Amounts use positive costs and signed cash flows. Inspect periods, units, debit and credit signs, totals and notes. Scans require a separate transcription.",
    );
    node(
      a,
      "p",
      "Rows append to " +
        p.name +
        ". To replace an example, start a new company.",
    );
    action(a, "New company", () => apply(fresh(), "Sources"));
    const file = input(a, "Choose source");
    file.type = "file";
    file.accept = ".xlsx,.csv,.pdf";
    file.onchange = async () => {
      const f = file.files[0];
      if (!f) return;
      if (f.size > 3000000) return msg("File exceeds 3 MB.", true);
      msg("Reading source locally…");
      try {
        const bytes = new Uint8Array(await f.arrayBuffer());
        let s = "";
        for (let i = 0; i < bytes.length; i += 8192)
          s += String.fromCharCode(...bytes.subarray(i, i + 8192));
        const d = await call("import", { file: f.name, bytes: btoa(s) });
        if (!file.isConnected) return;
        await edit(
          (x) => {
            x.rows.push(
              ...d.rows.map((v) => ({ ...v, ref: f.name + " · " + v.ref })),
            );
            x.sourceNotes.push(...d.notes);
            x.confirm = false;
          },
          page,
          "Imported " + f.name,
        );
      } catch (e) {
        msg(e.message, true);
      }
    };
    if (!p.rows.length) {
      node(a, "p", "No rows yet. You can also start with manual statements.");
      return;
    }
    if (p.sourceNotes.length) {
      let d = node(a, "details");
      node(
        d,
        "summary",
        "Headers, notes and unparsed text (" + p.sourceNotes.length + ")",
      );
      node(d, "pre", p.sourceNotes.join("\n"));
    }
    const x = chunk(
      "Reconcile source rows",
      "Matched means a recognized label and year. Check means manual review. The original stays visible. Formula values must be supplied manually. Excluded rows remain in the register.",
    );
    const bar = row(x),
      yr = input(bar, "Missing period", "2025", ["2025", "2024"]);
    const q = structuredClone(p),
      opts = [
        [-1, "Needs mapping"],
        [-2, "Exclude"],
        ...[...names, ...totals].map((n, i) => [i, n]),
      ];
    const controls = q.rows.map((v, i) => {
      const box = make("div"),
        ref = node(box, "details");
      node(ref, "summary", v.label);
      node(ref, "p", v.ref + " · " + (v.line || v.label));
      node(
        box,
        "small",
        (v.confidence || "Entered") +
          " · " +
          (v.raw ?? v.value) +
          " × " +
          (v.unit || 1) +
          (v.side ? " · " + v.side : ""),
      );
      const map = make("div"),
        cat = input(map, "Category", v.cat, opts),
        year = input(map, "Period", v.year, [
          ...new Set(["", "2025", "2024", String(v.year)]),
        ]);
      const values = make("div"),
        amount = input(values, "USD", v.value),
        ok = check(values, "Verified", v.accepted),
        repeat = check(values, "Allow repeat", v.repeat);
      if (["debit", "credit"].includes(v.side))
        cat.onchange = () => {
          ok.checked = false;
          const flip =
            [0, 5, 10, 11, 12, 13].includes(+cat.value) !==
            [0, 5, 10, 11, 12, 13].includes(v.cat);
          amount.value =
            flip && v.value !== ""
              ? v.value.startsWith("-")
                ? v.value.slice(1)
                : "-" + v.value
              : v.value;
          msg(
            "Check the normal balance sign after remapping the debit or credit.",
          );
        };
      return {
        cells: [box, map, values],
        year,
        ok,
        cat,
        read() {
          if (v.value !== amount.value || v.cat !== +cat.value)
            q.log.push(
              v.ref +
                " · " +
                v.label +
                " (" +
                v.value +
                ") to " +
                cat.selectedOptions[0].textContent +
                " (" +
                amount.value +
                ")",
            );
          if (v.cat !== +cat.value || String(v.year) !== year.value)
            delete v.key;
          Object.assign(v, {
            cat: +cat.value,
            year: year.value,
            value: amount.value,
            accepted: ok.checked,
            repeat: repeat.checked,
          });
        },
      };
    });
    action(bar, "Fill missing periods", () =>
      controls.forEach((c) => {
        if (!c.year.value) c.year.value = yr.value;
      }),
    );
    action(bar, "Verify mapped rows", () =>
      controls.forEach((c) => {
        if (+c.cat.value >= 0) c.ok.checked = true;
      }),
    );
    const save = () => {
      controls.forEach((c) => c.read());
      apply(q, page, "Reviewed source mappings");
    };
    action(bar, "Apply mappings", save, "primary");
    table(
      x,
      ["Source / original", "Mapping", "Working amount"],
      controls.map((c) => c.cells),
    );
    action(x, "Apply mappings", save, "primary");
  }
  function statements(start = 0, end = 21) {
    const x = chunk(
      start ? "Closing trial balance inputs" : "Statement builder",
      "Enter aggregate balances in USD. Expenses are positive. Negative cash movements use a minus sign. Blank inputs remain missing. Use Sources to correct imported values. Subaccounts are added to their parent.",
    );
    const a = row(x),
      yr = input(a, "Reporting year", "2025", ["2025", "2024"]);
    const area = node(x, "div");
    let fields = [];
    function redraw() {
      area.replaceChildren();
      fields = [];
      const q = yr.value === "2025";
      for (const [lo, hi, t] of [
        [0, 8, "Income statement"],
        [8, 14, "Balance sheet"],
        [14, 18, "Cash flow statement"],
        [18, 21, "Tax differences and payments"],
      ]) {
        if (lo < start || lo >= end) continue;
        node(area, "h3", t);
        const rows = names.slice(lo, hi).map((name, j) => {
          const k = j + lo,
            box = make("div"),
            val = p.rows.find((v) => v.key === k + yr.value);
          const f = input(box, name, val?.value ?? "");
          f.inputMode = "decimal";
          f.placeholder = p.rows.some((v) => v.cat === k && v.year === yr.value)
            ? "Additional amount"
            : "Missing";
          fields.push([k, f]);
          return [
            box,
            fmt(r.prior[k]),
            q ? fmt(r.before[k]) : "—",
            q ? fmt(r.after[k]) : "—",
          ];
        });
        for (const i of { 0: [21, 22, 23], 8: [24, 25, 26], 14: [27], 18: [] }[
          lo
        ])
          rows.push([
            make("strong", totals[i]),
            fmt(r.prior[i]),
            fmt(r.before[i]),
            fmt(r.after[i]),
          ]);
        table(
          area,
          [
            "Manual input · " + yr.value,
            "2024 input",
            "2025 original",
            "Adjusted",
          ],
          rows,
          [1, 2, 3],
        );
      }
    }
    yr.onchange = redraw;
    redraw();
    action(
      a,
      "Apply statement values",
      () =>
        edit(
          (z) => {
            for (const [k, f] of fields) {
              const key = k + yr.value;
              const old = z.rows.find((v) => v.key === key);
              if (old && old.value !== f.value) {
                z.log.push(
                  old.label +
                    " · " +
                    old.value +
                    " to " +
                    (f.value || "missing"),
                );
                old.value = f.value;
                old.accepted = !!f.value.trim();
              } else if (!old && f.value.trim())
                z.rows.push({
                  ...manual(k, f.value, yr.value),
                  key,
                  raw: f.value,
                });
            }
          },
          page,
          "Updated " + yr.value + " statement inputs",
        ),
      "primary",
    );
    const b = row(x),
      cat = input(
        b,
        "Parent",
        start,
        names.slice(start, end).map((n, i) => [start + i, n]),
      ),
      label = input(b, "Subaccount"),
      val = input(b, "Amount");
    action(b, "Add account", () => {
      if (!label.value.trim() || !val.value)
        return msg("Enter a label and amount.", true);
      edit(
        (z) =>
          z.rows.push(manual(+cat.value, val.value, yr.value, label.value)),
        page,
        "Added " + label.value,
      );
    });
  }
  function trial() {
    const a = chunk(
      "Closing balances",
      "After closing income to retained earnings. An income statement is still needed to estimate tax.",
    );
    table(
      a,
      ["Account", "Debit", "Credit"],
      r.after.slice(8, 14).map((v, i) => {
        let n = +v * (i < 2 ? 1 : -1);
        return [names[8 + i], fmt(Math.max(n, 0)), fmt(Math.max(-n, 0))];
      }),
      [1, 2],
    );
    node(a, "h3", "Balance gap   " + fmt(r.gap));
    statements(8, 14);
  }
  function journal() {
    const x = chunk(
      "Propose a balanced entry",
      "Books and tax applies the same change to both. Books only creates an offsetting permanent difference. Permanent and temporary entries affect only the tax bridge. Book profit changes close to retained earnings.",
    );
    const form = node(x, "div", undefined, "editor"),
      opts = names.slice(0, 14).map((n, i) => [i, n]);
    const date = input(form, "Date", "2025-12-31", null, "date"),
      memo = input(form, "Description"),
      ref = input(form, "Evidence"),
      kind = input(form, "Treatment", "Books and tax", [
        "Books and tax",
        "Books only",
        "Permanent",
        "Temporary",
      ]),
      dr = input(form, "Debit account", 2, opts),
      debit = input(form, "Debit USD"),
      cr = input(form, "Credit account", 8, opts),
      credit = input(form, "Credit USD");
    let replacing = -1;
    const preview = node(x, "div");
    form.oninput = () => preview.replaceChildren();
    action(
      x,
      "Preview entry",
      async () => {
        const j = {
          date: date.value,
          memo: memo.value,
          ref: ref.value,
          kind: kind.value,
          dr: +dr.value,
          cr: +cr.value,
          debit: debit.value,
          credit: credit.value,
          active: true,
        };
        const q = structuredClone(p);
        if (replacing >= 0) q.entries[replacing].active = false;
        q.entries.push(j);
        try {
          const z = await call("run", q);
          preview.replaceChildren();
          table(
            preview,
            ["Impact", "Before", "After"],
            [
              ["Book income", fmt(r.after[22]), fmt(z.after[22])],
              ["Taxable income", fmt(r.current[2]), fmt(z.current[2])],
              ["Tax", fmt(r.current[3]), fmt(z.current[3])],
            ],
            [1, 2],
          );
          action(
            preview,
            "Post entry",
            () =>
              apply(
                q,
                page,
                "Posted " +
                  j.memo +
                  (replacing >= 0 ? " replacing #" + (replacing + 1) : ""),
              ),
            "primary",
          );
        } catch (e) {
          msg(e.message, true);
        }
      },
      "primary",
    );
    const h = chunk(
      "Entry history",
      "Undo preserves the entry. A revision creates a replacement.",
    );
    table(
      h,
      ["Entry", "Debit / credit", "Amount", "Actions"],
      p.entries.map((j, i) => {
        const a = row(make("div"));
        action(a, j.active ? "Undo" : "Restore", () =>
          edit(
            (z) => (z.entries[i].active = !j.active),
            page,
            (j.active ? "Undid" : "Restored") + " #" + (i + 1),
          ),
        );
        if (j.active)
          for (const rev of [false, true])
            action(a, rev ? "Reverse" : "Revise", () => {
              preview.replaceChildren();
              replacing = rev ? -1 : i;
              date.value = j.date;
              memo.value = (rev ? "Reverse · " : "") + j.memo;
              ref.value = j.ref;
              kind.value = j.kind;
              dr.value = rev ? j.cr : j.dr;
              cr.value = rev ? j.dr : j.cr;
              debit.value = j.debit;
              credit.value = j.credit;
              memo.focus();
            });
        return [
          "#" +
            (i + 1) +
            " " +
            j.memo +
            " · " +
            j.date +
            " · " +
            j.ref +
            " · " +
            j.kind +
            (j.active ? "" : " · inactive"),
          names[j.dr] + " / " + names[j.cr],
          fmt(j.debit),
          a,
        ];
      }),
      [2],
    );
  }
  function bridge() {
    const a = chunk(
      "Book-to-tax reconciliation",
      "Analytical bridge in USD. Review the evidence for each signed adjustment. Positive differences increase the tax base.",
    );
    if (r.current[2] != null)
      waterfall(
        a,
        [r.after[22], r.after[19], r.after[20], r.current[2]].map(Number),
      );
    table(
      a,
      ["Component", "Original", "Adjusted"],
      [
        ["Income before taxes", 22],
        ["Permanent", 19],
        ["Temporary", 20],
      ]
        .map(([n, k]) => [n, fmt(r.before[k]), fmt(r.after[k])])
        .concat([
          ["Taxable income", fmt(r.base[2]), fmt(r.current[2])],
          ["Regular corporate tax", fmt(r.base[3]), fmt(r.current[3])],
          ["Due / (excess payments)", fmt(r.base[5]), fmt(r.current[5])],
        ]),
      [1, 2],
    );
    for (const k of [19, 20]) {
      const d = node(a, "details");
      node(d, "summary", names[k] + " · " + fmt(r.after[k]));
      p.rows
        .filter((x) => x.cat === k)
        .forEach((x) =>
          node(d, "p", x.ref + " · " + x.year + " · " + fmt(x.value)),
        );
      p.entries
        .filter(
          (j) =>
            j.active &&
            (k === 19 ? ["Permanent", "Books only"] : ["Temporary"]).includes(
              j.kind,
            ),
        )
        .forEach((j) =>
          node(d, "p", j.ref + " · " + j.memo + " · " + fmt(j.debit)),
        );
    }
    link(a, "Inspect sources", () => to("Sources"));
    link(a, "Review tax adjustments", () => to("Journal entries"));
  }
  function compare(a, items) {
    table(
      a,
      [
        "Scenario",
        "Entity",
        "Pretax",
        "Tax basis",
        "Regular tax",
        "SE tax",
        "After regular tax",
      ],
      items.map(([n, e, b, t, c, s, _, net]) => [
        n,
        e,
        ...[b, t, c, s, net].map(fmt),
      ]),
      [2, 3, 4, 5, 6],
    );
    const max = Math.max(1, ...items.map((x) => Number(x[4])));
    for (const [n, e, b, t, c] of items)
      if (c != null) {
        const f = node(a, "div", undefined, "bar");
        node(f, "span", n + " · " + e);
        const bar = node(f, "div");
        bar.style.width = (100 * c) / max + "%";
        node(f, "strong", fmt(c));
      }
  }
  function entities() {
    const a = chunk(
      "Same books, different classifications",
      "Regular corporate tax and self-employment tax cover different obligations. A dash means unavailable. Tax basis is a planning proxy before owner-level items. Compare like taxes only.",
    );
    compare(
      a,
      r.entities.map((x) => ["Current", ...x]),
    );
    table(
      a,
      ["Classification", "Review before comparing"],
      [
        [
          "C corporation",
          "Shareholder distributions, state and payroll taxes are excluded.",
        ],
        [
          "Sole proprietor",
          "Assumes no other wages, one active owner and supported annual profit up to $200,000. Excludes individual income tax.",
        ],
        [
          "S corporation",
          "Confirm eligibility, payroll, reasonable compensation and basis.",
        ],
        [
          "Partnership",
          "Check partner allocations, guaranteed payments and basis.",
        ],
        ["LLC", "Use the confirmed tax election in Settings."],
      ],
    );
    action(a, "Change classification", () => to("Settings"));
  }
  function planning() {
    const a = chunk(
      "Compare a hypothetical change",
      "Use signed changes from the current books. Enter increased expenses as positive amounts. Tax depreciation differences must be supplied separately. Saved alternatives recalculate when the baseline changes.",
    );
    const f = node(a, "div", undefined, "editor"),
      label = input(f, "Scenario name", "Alternative " + (p.plans.length + 1)),
      entity = input(f, "Tax classification", p.entity, types),
      values = [
        "Revenue change",
        "Operating cost change",
        "Book depreciation change",
        "Timing change",
      ].map((n) => input(f, n, "0"));
    const area = node(a, "div");
    let ticket = 0;
    function plan() {
      return {
        name: label.value,
        entity: entity.value,
        diff: values.map((x) => x.value),
      };
    }
    async function update() {
      let n = ++ticket;
      try {
        const z = await call("run", { ...p, plans: [plan()] });
        if (n !== ticket) return;
        area.replaceChildren();
        compare(area, [["Baseline", ...r.current], z.plans[0]]);
        const u = z.plans[0];
        node(
          area,
          "p",
          "Tax basis change   " +
            (u[3] != null && r.current[2] != null
              ? fmt(u[3] - r.current[2])
              : "—") +
            "   /   Regular tax change   " +
            (u[4] != null && r.current[3] != null
              ? fmt(u[4] - r.current[3])
              : "—"),
        );
      } catch (e) {
        area.textContent = e.message;
      }
    }
    f.oninput = update;
    update();
    action(
      a,
      "Keep scenario",
      () =>
        edit(
          (z) => z.plans.push(plan()),
          page,
          "Added scenario " + label.value,
        ),
      "primary",
    );
    if (p.plans.length) {
      const b = chunk(
        "Saved alternatives",
        "Book depreciation is a noncash expense. No automatic cash flow forecast or owner tax is included.",
      );
      compare(b, r.plans);
      p.plans.forEach((v, i) =>
        link(b, "Remove " + v.name, () =>
          edit((z) => z.plans.splice(i, 1), page, "Removed " + v.name),
        ),
      );
    }
  }
  function review() {
    const a = chunk(
      r.score + " / 100 · Internal readiness",
      "20 points off per blocking issue and 5 per review item, minimum 0. This checklist does not predict an IRS audit. Acknowledging an issue leaves the score unchanged.",
    );
    if (!r.issues.length)
      node(
        a,
        "p",
        "All automated checks passed. Confirm the assumptions and tax treatment with a professional.",
      );
    r.issues.forEach(([src, why, fix, dest, level, amount], i) => {
      const d = node(a, "div", undefined, "finding");
      node(
        d,
        "small",
        level + " · " + src + (amount == null ? "" : " · " + fmt(amount)),
      );
      node(d, "h3", why);
      node(d, "p", fix);
      const b = row(d);
      action(b, dest, () => to(dest), "primary");
      link(b, "View calculation", () => to("Tax analysis"));
      const reviewed = p.review.includes(i);
      action(b, reviewed ? "Reviewed" : "Mark reviewed", () => {
        p.review.push(i);
        p.log.push("Acknowledged " + src + " · " + why);
        paint();
      }).disabled = reviewed;
      link(b, "Export findings", () => downloadLab("xlsx"));
    });
    action(a, "Propose adjustment", () => to("Journal entries"));
    action(a, "Compare scenarios", () => to("Tax planning"));
  }
  function states() {
    const a = chunk(
      "State scope review",
      "State liability is unsupported. No state estimate is included in the federal totals.",
    );
    const f = input(a, "State and allocation notes", p.stateNote || "");
    action(a, "Record for reviewer", () =>
      edit((z) => (z.stateNote = f.value), page, "State review · " + f.value),
    );
    node(
      a,
      "p",
      "Collect nexus, receipts by jurisdiction, payroll, property, state modifications and applicable filing periods.",
    );
    const l = node(a, "a", "State government directories →");
    l.href = "https://www.usa.gov/state-governments";
  }
  function research() {
    const a = chunk(
      "Federal methodology · 2025",
      "Scope checked for the selected regular-tax and Schedule SE formulas only. TaxGuard uses deterministic Python calculations. No AI service receives records.",
    );
    const q = input(a, "Find a topic"),
      body = node(a, "div");
    q.oninput = () => {
      body.replaceChildren();
      for (const [title, text, url] of [
        [
          "Form 1120",
          "Apply 21% to nonnegative supported corporate taxable income. Deduct confirmed payments for a preliminary balance.",
          "https://www.irs.gov/pub/irs-pdf/i1120.pdf",
        ],
        [
          "Schedule SE",
          "Assume no other wages. Multiply net profit by 92.35%. Below $400 of net earnings, SE tax is zero in this example. Otherwise apply 12.4% up to $176,100 and 2.9% on net earnings.",
          "https://www.irs.gov/pub/irs-prior/f1040sse--2025.pdf",
        ],
        [
          "Scope exclusions",
          "No automatic section 179, bonus depreciation, 199A, loss carryovers, interest limits, deferred tax, credits, owner income tax or multiyear elections.",
          "https://www.irs.gov/forms-instructions",
        ],
      ])
        if ((title + text).toLowerCase().includes(q.value.toLowerCase())) {
          node(body, "h3", title);
          node(body, "p", text);
          node(body, "a", "IRS reference →").href = url;
        }
      if (!body.children.length) node(body, "p", "No matching topic.");
    };
    q.oninput();
    action(a, "Open case library", leave);
  }
  async function downloadLab(kind) {
    msg("Building the current report…");
    try {
      const res = await api("/lab/" + kind, p),
        a = make("a");
      a.href = URL.createObjectURL(await res.blob());
      a.download = "TaxGuard-Analysis." + kind;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 2000);
      msg("Report generated. Review all open findings.");
    } catch (e) {
      msg(e.message, true);
    }
  }
  function schedules() {
    const a = chunk(
      "Supporting schedules",
      "Standalone 2025 exercises for simple cases. Values stay separate from taxable income. Complete Settings first.",
    );
    if (p.year !== "2025" || p.jur !== "US federal" || !p.confirm) {
      link(a, "Confirm scope", () => to("Settings"));
      return;
    }
    const d = node(a, "details");
    node(d, "summary", "Capital gain or loss");
    const g = row(d),
      purchase = input(g, "Acquired", "2023-06-30", null, "date"),
      sale = input(g, "Sold", "2025-08-01", null, "date"),
      basis = input(g, "Verified basis"),
      proceeds = input(g, "Proceeds");
    const confirm = check(
      d,
      "Ordinary capital asset with confirmed basis and no other adjustments.",
    );
    action(d, "Calculate gain or loss", () => {
      if (!confirm.checked) return msg("Confirm asset and basis first.", true);
      edit(
        (z) =>
          (z.capital = {
            acquired: purchase.value,
            sold: sale.value,
            basis: basis.value,
            proceeds: proceeds.value,
          }),
        page,
        "Prepared capital schedule",
      );
    });
    if (r.capital) {
      const asset = r.capital.rows[0];
      node(
        a,
        "p",
        asset.holding +
          " term · " +
          fmt(asset.proceeds) +
          " less " +
          fmt(asset.basis) +
          " = " +
          fmt(asset.gain) +
          ". " +
          r.capital.limitation,
      );
    }
    if (
      ["Partnership", "S corporation"].includes(p.entity) &&
      r.current[2] != null
    ) {
      const h = input(a, "First owner share (%)", "50");
      const ok = check(
        a,
        "Confirm two constant ownership shares and proportional allocations under the agreement.",
      );
      action(a, "Allocate ordinary income", () => {
        if (!ok.checked) return msg("Confirm the allocation first.", true);
        edit((z) => (z.share = h.value), page, "Owner split confirmed");
      });
      if (r.owners)
        for (const [k, x] of Object.entries(r.owners))
          node(a, "p", k + " · " + fmt(x));
    }
  }
  function workpapers() {
    schedules();
    bridge();
    const a = chunk(
      "Review log",
      "The export includes the source register, statement values, closing balances, entries and findings.",
    );
    for (let line of p.log) node(a, "p", line);
    action(a, "Download Excel", () => downloadLab("xlsx"), "primary");
  }
  function reports() {
    const a = chunk(
      "Analysis package",
      "Educational draft in USD. Includes current project values, assumptions, sources, adjustments, findings, scenarios and references. Exports include unverified records.",
    );
    const b = row(a);
    action(b, "Download PDF", () => downloadLab("pdf"), "primary");
    action(b, "Download Excel", () => downloadLab("xlsx"));
    compare(a, [
      ["Original", ...r.base],
      ["Adjusted", ...r.current],
    ]);
  }
  function projects() {
    getStore();
    const a = chunk(
      "On this device",
      "Only explicitly saved analysis projects persist. This browser stores them without encryption. Save changes before switching. File downloads are separate.",
    );
    action(a, "New project", () => apply(fresh(), "Sources"));
    for (const [id, v] of Object.entries(stored)) {
      const b = row(a);
      node(b, "strong", v.name + " · " + v.year);
      action(b, "Open", () => apply(structuredClone(v), "Overview"));
      action(b, "Delete", () => {
        if (confirm("Delete this saved project?")) {
          delete stored[id];
          if (persist()) {
            if (p.id === id) apply(fresh(), "Saved projects");
            else paint();
          }
        }
      });
    }
    if (!Object.keys(stored).length) node(a, "p", "No saved projects yet.");
  }
  function settings() {
    const a = chunk(
      "Calculation assumptions",
      "Use the 2025 US federal calendar year only. Amounts omitted outside the required fields are assumed zero. Differences are signed, supplied by the preparer and not independently verified.",
    );
    const f = node(a, "div", undefined, "editor"),
      name = input(f, "Project name", p.name),
      year = input(f, "Tax year", p.year, ["2025", "2024", "2026"]),
      jur = input(f, "Jurisdiction", p.jur, ["US federal", "State only"]),
      entity = input(f, "Entity", p.entity, types),
      notes = input(f, "Preparation note", p.notes);
    const ok = check(
      a,
      "Confirm fictional records, classification, omitted zeros and supplied differences. No special tax items, credits or other wages.",
      p.confirm,
    );
    action(
      a,
      "Apply assumptions",
      () =>
        edit(
          (z) =>
            Object.assign(z, {
              name: name.value,
              year: year.value,
              jur: jur.value,
              share: z.entity === entity.value ? z.share : null,
              entity: entity.value,
              notes: notes.value,
              confirm: ok.checked,
            }),
          "Overview",
          "Updated assumptions",
        ),
      "primary",
    );
  }
  function leave() {
    pending = false;
    serial++;
    $("lab").hidden = true;
    $("home").hidden = false;
    $("workspace").hidden = true;
    state.opened = false;
    save();
    document.title = "TaxGuard AI | Federal tax analysis and workpapers";
    window.scrollTo(0, 0);
  }
  for (const button of document.querySelectorAll("#business button"))
    button.onclick = () => enter(true, button.dataset.mode);
  async function enter(example, destination = "Overview") {
    if (
      example &&
      p &&
      !confirm(
        "Open a fresh example? Save any unsaved changes before switching.",
      )
    )
      return;
    $("lab").hidden = false;
    $("home").hidden = $("workspace").hidden = true;
    state.opened = false;
    save();
    msg("Opening the Python workspace…");
    window.scrollTo(0, 0);
    try {
      await ready;
      if (example) {
        const a = sample();
        if (destination === "Compliance review") {
          a.rows[2].accepted = false;
          a.confirm = false;
        }
        await apply(a, destination);
      } else if (p) to(page);
      else await apply(fresh(), "Overview");
    } catch (e) {
      msg(e.message, true);
    }
  }
  function hero(i) {
    stage = i;
    const v = demo.after;
    const [title, lines] = [
      [
        "Income statement",
        [
          ["Revenue", v[0]],
          ["Cost of sales", v[1]],
          ["Gross profit", v[21]],
        ],
      ],
      [
        "Book-to-tax bridge",
        [
          ["Book income", v[22]],
          ["Permanent difference", v[19]],
          ["Temporary difference", v[20]],
          ["Taxable income", demo.current[2]],
        ],
      ],
      [
        "Federal estimate",
        [
          ["Regular tax", demo.current[3]],
          ["Estimated payments", v[18]],
          ["Balance due", demo.current[5]],
        ],
      ],
    ][i];
    $("caption").textContent = title;
    const a = $("demoLines");
    a.replaceChildren();
    lines.forEach(([k, v], j) => {
      const b = node(a, "div", undefined, "demoLine");
      node(b, "span", k);
      node(b, "strong", fmt(v));
      const rule = node(b, "div");
      rule.style.width =
        Math.max(
          3,
          (Math.abs(+v) / Math.max(...lines.map((x) => Math.abs(+x[1])))) * 100,
        ) + "%";
    });
    Array.from($("stages").children).forEach((b, j) =>
      b.setAttribute("aria-pressed", String(j === i)),
    );
  }
  const ready = (async () => {
    [names, totals] = await call("catalog", {});
    demo = await call("run", sample());
    ["01  Books", "02  Adjustments", "03  Tax"].forEach((s, i) =>
      action($("stages"), s, () => hero(i)),
    );
    hero(0);
  })();
  ready.catch((e) => ($("demoLines").textContent = e.message));
  $("start").onclick = $("launchTop").onclick = () => enter(false);
  $("tour").onclick = () => enter(true);
  $("leave").onclick = leave;
  $("saveLab").onclick = () => p && saveProject();
  $("exportLab").onclick = () => p && to("Reports");
  document.querySelector(".wordmark").addEventListener("click", leave);
  $("launch").onclick = () => visit("FIC-V3-01", "Documents & intake");
  function theme(d) {
    document.documentElement.classList.toggle("night", d);
    $("theme").textContent = d ? "Light" : "Dark";
    try {
      localStorage.setItem("tg-theme", d ? "night" : "day");
    } catch {}
  }
  try {
    theme(localStorage.getItem("tg-theme") === "night");
  } catch {}
  $("theme").onclick = () =>
    theme(!document.documentElement.classList.contains("night"));
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches)
    window.addEventListener(
      "scroll",
      () => {
        if (!$("home").hidden)
          $("showcase").style.setProperty(
            "--shift",
            Math.min(22, scrollY * 0.06) + "px",
          );
      },
      { passive: true },
    );
})();
