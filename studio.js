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
    "Settings","Registers","Deductions","Draft 1120",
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
      const output = await call("secure-run", x);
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
    const groups=[['Engagement overview',0,14,13],['Financial records',1,2,3,15,4],['Tax reconciliation',5,16,10],['Scenario analysis',7,6,9],['Draft returns',17],['Review and workpapers',8,11,12]];
    for(const [heading,...ids] of groups){
      node(nav,'div',heading,'nav-group');
      for(const i of ids){const b=action(nav,views[i],()=>to(views[i]),'tab');
        if(i===id){b.setAttribute('aria-current','page');requestAnimationFrame(()=>{nav.scrollLeft=b.offsetLeft-12})}
      }
    }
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
      settings,register,treatments,draftCorporate,
    ][id]();
    enhance(id);
  }
  function register(){
    const a=chunk('Supporting registers','Use fictional source references. Line items add to the statement. Avoid double counting aggregate balances. Edit mappings in Sources.');
    const cats=[['General ledger',null],['Expense register',2],['Depreciation schedule',3],['Payment schedule',18]];
    const group=input(a,'Schedule','0',cats.map(([l],i)=>[i,l]));
    const c=input(a,'Classification',2,names.map((n,i)=>[i,n]));
    const l=input(a,'Account or item'),v=input(a,'USD'),ref=input(a,'Evidence reference');
    group.onchange=()=>{let k=cats[group.value][1];c.disabled=k!==null;if(k!==null)c.value=k};
    action(a,'Record item',()=>{
      if(!l.value.trim()||!v.value.trim()||!ref.value.trim())return msg('Provide an account, amount and source.',true);
      edit(z=>{z.rows.push({...manual(+c.value,v.value,'2025',l.value),ref:ref.value,register:cats[group.value][0]});z.confirm=false},page,'Added '+l.value+' / '+v.value+' / '+ref.value);
    },'primary');
    const b=chunk('Account order','Changes are logged. Exclude imported records in Sources to keep the original available.');
    table(b,['Record','Category','USD','Actions'],p.rows.map((v,i)=>{
      const controls=make('div'),label=input(controls,'Label',v.label);
      action(controls,'Rename',()=>{if(label.value.trim())edit(z=>z.rows[i].label=label.value,page,v.label+' → '+label.value)});
      for(const [dir,t] of [[-1,'Move up'],[1,'Move down']])if(p.rows[i+dir])action(controls,t,()=>edit(z=>{const list=z.rows;[list[i],list[i+dir]]=[list[i+dir],list[i]]},page,t+' / '+v.label));
      if(v.register||v.ref.startsWith('Manual'))action(controls,'Remove',()=>edit(z=>{z.rows.splice(i,1);z.confirm=false},page,'Removed '+v.label+' / '+v.value+' / '+v.ref));
      return [(v.register||v.ref)+' · '+v.year,names[v.cat]||totals[v.cat-21]||'Review',v.value,controls]
    }));
    link(b,'Review sources',()=>to('Sources'));
  }
  function treatments(){
    const a=chunk('Deduction review','Record tax-only differences without changing book expenses. A supplied tax amount needs independent support. Enter adjustments only once. Credits require separate review.');
    const eligible=p.rows.map((v,i)=>[i,v]).filter(([,v])=>v.year==='2025'&&v.accepted&&[2,3,4,6].includes(v.cat));
    if(!eligible.length) return link(a,'Enter expenses first',()=>to('Financial statements'));
    const account=input(a,'Expense',eligible[0][0],eligible.map(([i,v])=>[i,v.label+' · '+v.value]));
    const kind=input(a,'Treatment',0,[[0,'Qualifying business meals · 50%'],[1,'Government penalty · no exception'],[2,'Depreciation · supported schedule']]);
    const amt=input(a,'Tax depreciation if applicable'),evidence=input(a,'Evidence'),ok=check(a,'I checked the treatment, exceptions and evidence. No duplicate adjustment.',false);
    node(a,'p','Meals and penalties are permanent. Depreciation timing can reverse. Check IRC §§274, 162(f), 167 and 168.');
    const links=node(a,'div');
    links.innerHTML=guide(0,'Meals')+' · '+guide(1,'Penalties')+' · '+guide(2,'Depreciation');
    action(a,'Propose adjustment',async()=>{
      const v=p.rows[account.value];
      if(!ok.checked||!evidence.value.trim()||(+kind.value===2)!==(v.cat===3))return msg('Check the account type and supply evidence and confirmation.',true);
      try{
        const item=await call('treatment',{kind:+kind.value,book:v.value,tax:amt.value});
        await edit(z=>{z.rows.push({...manual(item.cat,item.value,'2025',v.label+' / '+item.rule),ref:evidence.value,accepted:false,decision:'Pending',origin:v.ref,book:v.value,allowed:item.tax});z.confirm=false},page,'Proposed '+item.rule+' / '+item.value+' / '+v.ref);
      }catch(e){msg(e.message,true)}
    },'primary');
    p.rows.forEach((v,i)=>{
      if(![19,20].includes(v.cat)&&!v.decision)return;
      const b=chunk(v.label,(v.origin||v.ref)+' · '+(v.decision||(v.accepted?'Supplied':'Pending')));
      node(b,'p',(v.book?'Book '+v.book+' / allowed '+v.allowed+' / ':'')+'Adjustment '+v.value+' · '+v.ref);
      for(const k of ['Accept','Reject'])action(b,k,()=>edit(z=>{Object.assign(z.rows[i],{accepted:k==='Accept',decision:k==='Accept'?'Accepted':'Rejected'});z.confirm=false},page,k+' / '+v.label+' / '+v.value));
    });
    link(a,'Modify amounts or mappings',()=>to('Sources'));
    link(a,'Confirm scope in Settings',()=>to('Settings'));
  }
  function draftCorporate(){
    const a=chunk('Form 1120 · DRAFT — NOT FOR FILING','Partial 2025 federal mapping. Review eligibility, gross income, deductions, credits, tax penalties, all missing fields and supporting schedules separately.');
    if(r.current[3]==null)return link(a,'Resolve scope and classification first',()=>to('Compliance review'));
    const c=r.current;
    table(a,['Line','Source','USD'],[
      ['28 / 30','Taxable income under confirmed assumptions',fmt(c[2])],
      ['Schedule J 1a / 12 → 31','Regular federal tax only',fmt(c[3])],
      ['Schedule J 14 / 23 → 33','Estimated payments only',c[5]==null?'Review':fmt(r.after[18])],
      [c[5]==null?'35 / 36':+c[5]<0?'36':'35','Illustrative balance before penalties',c[5]==null?'Review':fmt(Math.abs(+c[5]))]
    ],[2]);
    node(a,'a','Check 2025 Form 1120 ↗').href='https://www.irs.gov/pub/irs-prior/f1120--2025.pdf';
    link(a,'Reconcile book income',()=>to('Tax analysis'));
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
      ["Book pretax income", [0,1,2].every(k=>r.have.includes(k)) ? fmt(r.after[22]) : "—"],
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
      "Fictional CSV, JSON, XLSX or text PDF up to 3 MB. Amounts use positive costs and signed cash flows. Inspect periods, units, debit and credit signs, totals and notes. Scans require a separate transcription.",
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
    file.accept = ".xlsx,.csv,.pdf,.json,.txt";
    const mode=input(a,"File type","records",[["records","Financial records or AuditGuard package"],["tax","Synthetic W-2 or 1099 template"]]);
    const consent=check(a,"This FIC- file contains only fictional training records and no identifiers.",false);
    a.append(file.parentNode);
    action(a,"Review bundled AuditGuard transfer",async()=>reviewTransfer(await call("course",{})));
    file.onchange = async () => {
      const f = file.files[0];
      if (!f) return;
      file.value="";if(!consent.checked||!f.name.startsWith("FIC-"))return msg("Confirm fictional use and choose a filename beginning FIC-.",true);
      if (f.size > 3000000) return msg("File exceeds 3 MB.", true);
      msg("Reading source locally…");
      try {
        const bytes = new Uint8Array(await f.arrayBuffer());
        let s = "";
        for (let i = 0; i < bytes.length; i += 8192)
          s += String.fromCharCode(...bytes.subarray(i, i + 8192));
        const d = await call("load", {file:f.name,bytes:btoa(s),synthetic:consent.checked,mode:mode.value,seen:p.hashes||[]});
        if(d.audit)return reviewTransfer(d.audit);
        if(d.backup){
          if(confirm("Open this fictional backup? This replaces unsaved changes."))await apply(d.backup,"Overview");
          return;
        }
        if(d.tax)return inspectTax(d);
        if(!d.rows.length)return msg("No supported amounts. Review the template and period.",true);
        if (!file.isConnected) return;
        await edit(
          (x) => {
            (x.hashes??=[]).push(d.digest);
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
          if(v.decision && (v.value!==amount.value||v.cat!==+cat.value||v.year!==year.value)) v.decision=+cat.value===-2?"Rejected":"Pending"; Object.assign(v, {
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
      q.confirm=false; apply(q, page, "Reviewed source mappings");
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
            z.confirm=false; for (const [k, f] of fields) {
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
        .map(([n, k]) => [n, fmt(k===22?![0,1,2].every(i=>r.have.includes(i))?null:r.before[k]:r.have.includes(k)?r.before[k]:null), fmt(r.trace.steps[k===22?0:k===19?1:2].result)])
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
      "Client profile and calculation assumptions",
      "Use the 2025 US federal calendar year only. Amounts omitted outside the required fields are assumed zero. Differences are signed, supplied by the preparer and not independently verified.",
    );
    const f = node(a, "div", undefined, "editor"),
      name = input(f, "Project name", p.name), method = input(f,"Accounting method",p.method||"Unconfirmed",["Unconfirmed","Cash","Accrual","Other — review"]),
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
              name: name.value, method:method.value,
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
      await startEngine();
      if (example) {
        const a = sample();
        if (destination === "Compliance review") {
          a.rows[2].accepted = false;
          a.confirm = false;
        }
        await apply(a, destination);
      } else if (p) to(destination);
      else await apply(fresh(), destination);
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
  let startPromise;
  const startEngine=()=>startPromise??=(async () => {
    await loadEngagements();
    [names, totals] = await call("catalog", {});
    demo = await call("run", sample());
    ["01  Books", "02  Adjustments", "03  Tax"].forEach((s, i) =>
      action($("stages"), s, () => hero(i)),
    );
    hero(0);
  })();
  
  $("start").onclick = $("launchTop").onclick = () => enter(false);
  $("tour").onclick = () => enter(true);
  $("leave").onclick = leave;
  $("saveLab").onclick = () => p && saveProject();
  $("exportLab").onclick = () => p && to("Reports");
  document.querySelector(".wordmark").addEventListener("click", leave);
  $("launch").onclick = async () => {await startEngine();return visit("FIC-V3-01", "Documents & intake")};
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
  const base=DATA_HERE;
  let x=base, step=-1, stageIndex=0, entityIndex=0, plans=[], generation=0;
  const usd=v=>(v<0?'−':'')+'$'+Math.abs(v).toLocaleString('en-US',{maximumFractionDigits:2});
  const signed=v=>(v>0?'+':'')+usd(v);
  const put=(id,s)=>$(id).innerHTML=s;
  const labels=['Revenue','Operating expenses','Business meals','Regulatory penalties','Book depreciation','Tax depreciation','Estimated payments'];
  const refs=['p463','i1120','p946','f1120','i1120'];
  const guide=(i,title)=>'<a target="_blank" rel="noopener" href="https://www.irs.gov/pub/irs-prior/'+refs[i]+'--2025.pdf">'+title+' ↗</a>';
  const line=(k,v,cls='')=>'<div class="amount '+cls+'"><span>'+k+'</span><strong>'+(typeof v==='number'?usd(v):v)+'</strong></div>';
  const rows=arr=>arr.map(a=>line(...a)).join('');
  const star='<svg width="26" height="26" viewBox="0 0 40 40" aria-hidden="true"><path fill="currentColor" d="M20 0L24 16L40 20L24 24L20 40L16 24L0 20L16 16Z M5 5L15 11L11 15Z M35 5L29 15L25 11Z M35 35L25 29L29 25Z M5 35L11 25L15 29Z"/></svg>';
  const stamp='<div class="stamp">'+star+' Northstar <small>FY 2025</small></div>';
  const paper=(title,content,foot='Northstar Financial Solutions, Inc. &nbsp; · &nbsp; Fictional')=>stamp+'<h3>'+title+'</h3><div class="period">Year ended December 31, 2025 &nbsp; · &nbsp; USD</div>'+content+'<div class="docfoot">'+foot+'</div>';
  const btn=(t,attr)=>'<button '+attr+'>'+t+'</button>';
  const editLink=btn('Review assumptions ↗','data-scope');
  const exportsUI=btn('Excel workbook ↓','data-file="xlsx"')+btn('PDF report ↓','data-file="pdf"')+'<div role="status" class="filemsg"></div>';
  function chart(y){
    const [a,b,c]=y.diff, totals=[+y.book,+y.book+a,+y.book+a+b,+y.book+a+b+c];
    const min=Math.min(...totals),range=Math.max(1,Math.max(...totals)-min);
    const height=n=>73-(n-min)*60/range;
    return '<svg class="falls" viewBox="0 0 300 120" role="img" aria-label="Book income to taxable income waterfall">'+[0,1,2,3,4].map((i)=>{
      const top=height(totals[Math.min(3,i)]),prev=i===0||i===4?92:height(totals[i-1]),left=6+i*60;
      return '<rect x="'+left+'" y="'+Math.min(top,prev)+'" width="46" height="'+Math.max(.6,Math.abs(top-prev))+'" fill="'+(['#355f50','#be9048','#be9048','#248563','#102d25'][i])+'"/>'+(i<4?'<path d="M'+(left+46)+' '+top+'h14" stroke="#70857d" stroke-dasharray="2 2"/>':'')+'<text x="'+(left+23)+'" y="109" text-anchor="middle" font-size="10">'+['Books','Meals','Fines','Dep.','Taxable'][i]+'</text>';
    }).join('')+'</svg>';
  }
  function docs(y){
    const [r,o,m,f,b,t,pay]=y.values,[a,c,d]=y.diff;
    const books=labels.slice(0,5).map((l,i)=>[l,y.values[i],i===0?'gross':i===2?'reviewline':'']);
    const adjusted=y.book+a+c+d, full=y.flags.every(Boolean);
    const bridge=rows([['Pretax book income',y.book],['Meals',signed(a)],['Regulatory penalties',signed(c)],['Depreciation',signed(d)],['Federal taxable income',adjusted,'total']]);
    const draft=rows([['1a / 11 &nbsp; Gross receipts & income',r],['20 &nbsp; Depreciation',t],['27 &nbsp; Total deductions',r-adjusted],['30 &nbsp; Taxable income',adjusted],['31 &nbsp; Tax · Sch. J 1a / 12',y.tax],['33 &nbsp; Payments · J 14 / 23',pay],[y.due>=0?'35 &nbsp; Amount owed':'36 &nbsp; Overpayment',Math.abs(y.due),'total']]);
    const calc=rows([['Taxable income',y.income],['Regular corporate rate','21%'],['Federal income tax',y.tax,'gross'],['Estimated payments',pay],[y.due>=0?'Remaining balance':'Excess payment',Math.abs(y.due),'total']]);
    const sheets=['Summary','Profile','Books','Bridge','Deductions','Timing','Federal','Payments','Review','Planning','Draft 1120','References'];
    return [
      paper('Income statement',rows([...books,['Total expenses',y.expenses,'subtotal'],['Pretax book income',y.book,'total']])),
      paper('Account classification',rows([['Revenue','Ordinary'],['Operations','Deductible'],['Business meals','Limited','reviewline'],['Regulatory penalties','Review','reviewline'],['Depreciation','Timing'],['Pretax book income',y.book,'total']])),
      paper('Business meals',line('Book expense',m)+'<div class="halves"><span>Allowed<br>'+usd(m-a)+'</span><span>Excluded<br>'+usd(a)+'</span></div>'+rows([['Permanent difference',signed(a)],['Federal tax impact',signed(y.effects[0])],['Running income',y.book+a,'total']])),
      paper('Regulatory penalties',rows([['Agency order · NS-02',f,'reviewline'],['Federal deduction',0],['Permanent difference',signed(c)],['Federal tax impact',signed(y.effects[1])],['Running income',y.book+a+c,'total']])),
      paper('Depreciation timing',[[b,'Book'],[t,'Tax']].map(([v,l])=>line(l,v)+'<div class="bar" style="width:'+100*v/Math.max(b,t,1)+'%"></div>').join('')+rows([['Temporary difference',signed(d)],['Federal tax impact',signed(y.effects[2])],['Running income',adjusted,'total']]),'Current deduction → possible reversal in later years'),
      paper('Book-to-tax bridge',bridge+chart(y),'Waterfall shows relative movement · truncated scale'),
      paper(full?'Federal calculation':'Hypothetical only',calc),
      paper('Tax comparison',rows([['Before reconciliation',y.raw],['With selected adjustments',y.tax],['Permanent',signed(y.perm)],['Temporary',signed(y.temp)],['Taxable income',y.income],['Tax difference',signed(y.delta),'total']])),
      full?paper('Form 1120','<div class="draft">DRAFT — NOT FOR FILING</div>'+draft,'Partial mapping · all omitted fields require review'):paper('Draft withheld','Restore the three required treatments to preview Form 1120.'),
      paper('Workpapers.xlsx','<div class="sheets">'+sheets.map((l,i)=>'<span>'+String(i+1).padStart(2,'0')+' &nbsp; '+l+'</span>').join('')+'</div>'+line('Federal tax',y.tax,'total'),'DRAFT — NOT FOR FILING · Fictional data')
    ];
  }
  function deck(){
    const d=docs(base);
    put('ledger','<div class="xlhead">▦ &nbsp; Northstar_2025.xlsx</div><div class="cells"><b>Trial balance</b>'+labels.slice(0,5).map((l,i)=>line(l,base.values[i])).join('')+line('Book income',base.book)+'</div>');
    put('irs','<strong>1120</strong> &nbsp; U.S. Corporation Income Tax Return<hr><b>2025 &nbsp; / &nbsp; DRAFT</b>'+d[8]);
    put('ticket','<div>Book-to-tax reconciliation <span>↗</span></div><strong>'+usd(base.income)+'</strong><small>Federal taxable income</small><svg viewBox="0 0 102 70" aria-hidden="true">'+[base.book,base.book+base.diff[0],base.book+base.perm,base.income].map((v,i)=>'<rect x="'+i*26+'" y="'+(64-(v-135000)/340)+'" width="19" height="'+(v-135000)/340+'" fill="'+['#689c85','#8ec7a5','#b9e6be','#f1f4de'][i]+'"/>').join('')+'</svg>');
    put('finish',[5,6,8,9].map(i=>'<div>'+d[i]+'</div>').join(''));
  }
  function chapters(){
    const [r,o,m,f,b,t,pay]=base.values;
    const scenes=[
      ['Profit is only<br>the beginning.','Northstar Financial Solutions, Inc. is a fictional domestic C corporation. Follow its 2025 income statement from the ledger to the federal return.',usd(r)+' − '+usd(base.expenses)+' = '+usd(base.book)],
      ['What counts for tax?','Does '+usd(base.book)+' of accounting profit mean '+usd(base.book)+' of taxable income?','Not necessarily.'],
      ['Not every expense is a tax deduction.','Northstar has receipts and a business purpose for its meals. The ordinary 50% limit applies. The excluded half increases taxable income permanently.',guide(0,'IRC §274 · 2025 Publication 463')],
      ['A cost stays on the books.','The agency order documents a regulatory violation. No restitution, remediation or compliance exception applies. Keep the expense on the books and add it back for tax.',guide(1,'IRC §162(f) · Form 1120 instructions')],
      ['The timing matters.','The fictional fixed-asset schedule supports '+usd(t)+' of tax depreciation. The extra deduction may reverse later. No asset class, election or lifetime savings are assumed.',guide(2,'IRC §§167–168 · 2025 Publication 946')],
      ['Every difference explained. Every deduction supported.','Permanent differences of '+signed(base.perm)+' and a temporary difference of '+signed(base.temp)+' move book income by '+signed(base.net)+'.','Books → Federal taxable income'],
      ['Know what you owe. Understand why.',usd(base.income)+' × 21% = '+usd(base.tax)+'. After '+usd(pay)+' in estimated payments, '+usd(base.due)+' remains. This excludes additional taxes, penalties and interest.',guide(4,'IRC §11 · 2025 Schedule J instructions')],
      ['Test each adjustment.','Using book profit alone understates the example’s tax by '+usd(base.delta)+'. Switch off a required adjustment to see a hypothetical comparison only.','<div id="toggles"></div><div id="live" aria-live="polite"></div>'],
      ['Trace the draft return.','Schedule M-1 shows book depreciation of '+usd(b)+' on 5a and tax depreciation of '+usd(t)+' on 8a. The bridge shows the net movement. Identity, attachments and unsupported fields remain open.',guide(3,'2025 Form 1120 · Check the lines')],
      ['From financial records to tax intelligence.','Twelve linked schedules bring the source amounts, assumptions, draft mapping and open questions together.','<div>'+exportsUI+'</div>']
    ];
    put('story',scenes.map(([h,p,f],i)=>'<article '+({0:'id="books"',2:'id="changes"',6:'id="tax"'}[i]||'')+' class="'+(i>=2&&i<6?'darkroom':'')+'"><div><div class="kicker">'+(i<2?'01 &nbsp; / &nbsp; Understand the books':i<6?'02 &nbsp; / &nbsp; Discover what changes for tax':'03 &nbsp; / &nbsp; Turn complexity into clarity')+'</div><h2>'+h+'</h2><p>'+p+'</p><div class="insight">'+f+'</div>'+editLink+' <a class="skipfilm" href="#intel">Skip demo ↓</a></div><div class="flat" aria-hidden="true"></div></article>').join(''));
    put('toggles',labels.slice(2,5).map((l,i)=>'<label><input type="checkbox" checked data-toggle="'+i+'">'+l+'</label>').join(''));
  }
  let scenes,frames;
  function paintStory(){
    frames=docs(base);
    const sim=docs(x);
    frames[7]=sim[7]+line(x.due<0?'Excess':'Due',Math.abs(x.due));
    document.querySelectorAll('.flat').forEach((el,i)=>el.innerHTML=frames[i]);
    put('live',x.flags.every(Boolean)?'All treatments applied.':'Hypothetical only · '+usd(x.tax)+' federal tax');
    step=-1;scrollFilm();
  }
  const reduce=matchMedia('(prefers-reduced-motion: reduce)');
  function scrollFilm(){
    if($('home').hidden||!frames)return;
    let next=0;
    for(let i=0;i<scenes.length;i++)if(scenes[i].getBoundingClientRect().top<innerHeight*.52)next=i;
    const progress=Math.max(0,Math.min(1,scrollY/Math.max(1,$('opening').offsetHeight*.8)));
    $('scene').style.setProperty('--pr',progress);
    if(step!==next){
      step=next;$('scene').dataset.staged=next?'yes':'no';put('sheet',frames[next]);
      if(!reduce.matches&&next)$('sheet').animate([{transform:'translateY(14px) rotate(-1deg)',opacity:.78},{transform:'none',opacity:1}],{duration:470,easing:'ease-out'});
    }
    const section=document.elementFromPoint(12,Math.min(innerHeight-1,85));
    document.body.classList.toggle('lightbar',!section?.closest('.darkroom'));
  }
  let queued=false;
  function queue(){if(!queued){queued=true;requestAnimationFrame(()=>{queued=false;scrollFilm()})}}
  addEventListener('scroll',queue,{passive:true});addEventListener('resize',queue);
  function menu(id,items,selected,attr){
    put(id,items.map((l,i)=>btn('<small>0'+(i+1)+'</small> '+l+' <span>↗</span>',attr+'="'+i+'" aria-pressed="'+(i===selected)+'"')).join(''));
  }
  const stages2=['Source financials','Tax classification','Book-to-tax reconciliation','Deductions','Taxable income','Tax calculation','Draft return','Workpapers'];
  function explorer(){
    const d=docs(x);
    menu('stageList',stages2,stageIndex,'data-view');
    const i=[0,1,5,2,5,6,8,9][stageIndex];
    put('detail','<div class="preview">'+d[i]+'</div>'+(i===9?exportsUI:'')+'<a href="#plan">Change inputs ↓</a> '+editLink+
      [0,1,2].map((j)=>'<details><summary>'+labels[j+2]+' &nbsp; '+signed(x.diff[j])+'</summary>'+rows([['Book',x.values[j+2]],['Allowed',x.values[j+2]-x.diff[j]],['Tax effect',signed(x.effects[j])]])+'<p>'+['Permanent · verify receipts and business purpose.','Permanent · review agency order and statutory exceptions.','Temporary · verify basis, timing and future reversal.'][j]+' '+base.project.sourceNotes[4+j]+'</p>'+guide(j,['§274 · Deductions','§162(f) · Deductions','§§167–168 · Timing'][j])+' · Review required</details>').join(''));
    if(i===9){
      const box=node($('detail'),'div');box.id='workPreview';
      $('detail').prepend(box);
      box.textContent='Loading schedules…';
      call('star/sheets',{values:x.values,flags:base.flags,plans:plans.map(y=>y.values)}).then(data=>{
        box.replaceChildren();
        const sel=input(box,'Preview schedule','Summary',Object.keys(data));
        const body=node(box,'div');
        const update=()=>{
          body.replaceChildren();
          const lines=data[sel.value],size=Math.max(...lines.map(l=>l.length));
          table(body,Array.from({length:size},(_,i)=>String.fromCharCode(65+i)),lines);
          body.insertAdjacentHTML('beforeend',btn('Schedule PDF ↓','data-file="pdf" data-one="yes"')+'<div class="filemsg" role="status"></div>');
        };
        sel.onchange=update;update();
      }).catch(e=>box.textContent=e.message);
    }
  }
  function entity(){
    const types=['Sole proprietorship','Partnership','S corporation','C corporation'];
    menu('entityList',types,entityIndex,'data-type');
    put('entityText','<h3>'+types[entityIndex]+'</h3>'+line('Same 2025 book income',x.book)+'<p>'+[
      'One owner generally reports business profit on Schedule C. Review Schedule SE, other wages and QBI eligibility. Owner draws do not set taxable profit.',
      'Partners need allocations, basis and guaranteed payment details. Review Form 1065, K-1s and each partner’s self-employment treatment.',
      'Verify election and shareholder eligibility. Review reasonable compensation, payroll taxes, basis and distributions before calculating owner income.',
      'Regular corporate tax in this example is '+usd(x.tax)+'. Dividends may create a second owner-level tax. Review salaries, payroll, retained earnings and distributions separately.'
    ][entityIndex]+'</p><p>Federal classification can differ from legal form. Combined tax is unavailable without owner returns, compensation and distribution facts. No ranking is implied.</p>'+btn('Open entity tools ↗','data-project="Entity comparison"'));
  }
  function results(){
    const compare=(l,a,b)=>'<div class="compare"><span>'+l+'</span><b>'+a+'</b><b>'+b+'</b></div>';
    put('comparison',compare('2025 federal','Original','Revised')+[['Taxable income','income'],['Federal tax','tax'],['Due / (excess)','due']].map(([l,k])=>compare(l,usd(base[k]),usd(x[k]))).join('')+line('Current tax change',signed(x.tax-base.tax),'total')+line('Expense change before depreciation',signed(x.expenses-x.values[4]-base.expenses+base.values[4]))+'<p>Verify costs, receipts and depreciation eligibility. Timing differences can reverse. Cash cost depends on payment dates. A tax reduction alone cannot justify spending.</p>'+guide(4,'2025 corporate instructions')+'<div>'+exportsUI+'</div>');
    put('plans',plans.map((a,i)=>btn('Plan '+(i+1)+' · '+usd(a.tax)+' tax','data-plan="'+i+'"')+btn('Remove','data-remove="'+i+'"')).join('<br>'));
  }
  const form=$('inputs');
  function setFields(v){v.forEach((n,i)=>form.elements['v'+i].value=n)}
  async function compute(values,flags=[true,true,true],simulation=false){
    const seq=++generation;
    try{
      const data=await call('star/model',{values,flags});
      if(seq!==generation)return;
      for(const k of ['book','income','tax','due','raw','delta','perm','temp','expenses','net'])data[k]=Number(data[k]);
      for(const k of ['diff','effects'])data[k]=data[k].map(Number);
      if(simulation){
        const sim=docs(data);
        frames[7]=sim[7]+line(data.due<0?'Excess':'Due',Math.abs(data.due));
        document.querySelectorAll('.flat')[7].innerHTML=frames[7];
        put('live',(flags.every(Boolean)?'All treatments applied':'Hypothetical only')+' · '+usd(data.tax)+' tax · '+usd(data.due)+' due / (excess)');
        step=-1;scrollFilm();return;
      }
      x=data;setFields(x.values);explorer();entity();results();
      $('calcMsg').textContent='Updated. The scrolling story keeps the original example.';
    }catch(e){$(simulation?'live':'calcMsg').textContent=e.message}
  }
  function setup(){
    deck();chapters();scenes=[...document.querySelectorAll('#story article')];paintStory();explorer();entity();
    put('inputs',labels.map((l,i)=>'<label>'+l+'<input required min="0" max="999999999" type="number" name="v'+i+'" value="'+base.values[i]+'"></label>').join('')+'<button>Recalculate ↗</button>'+btn('Save a copy','type="button" id="copyPlan"')+btn('Reset','type="button" id="resetPlan"')+'<p role="status" id="calcMsg">Whole USD · Copies stay in this tab until closed.</p>');
    results();
    form.oninput=()=>$('calcMsg').textContent='Unapplied changes. Reports use the last calculation.';
    form.onsubmit=e=>{e.preventDefault();compute(labels.map((_,i)=>form.elements['v'+i].valueAsNumber))};
    $('copyPlan').onclick=()=>{if(plans.length===20)return $('calcMsg').textContent='Remove a plan before adding more.';if(!form.reportValidity())return;const v=labels.map((_,i)=>form.elements['v'+i].valueAsNumber);if(v.some((n,i)=>x.values[i]!==n))return $('calcMsg').textContent='Recalculate before saving.';plans.push(x);results()};
    $('resetPlan').onclick=()=>compute(base.values);
    $('toggles').onchange=()=>compute(base.values,[...$('toggles').querySelectorAll('input')].map(el=>el.checked),true);
    put('assumptions',base.project.sourceNotes.map(l=>'<p>'+l+'</p>').join('')+'<p>These conditions define the supported example. Other facts need review.</p>'+rows(labels.map((l,i)=>[l,base.values[i]]))+'<a href="#plan">Edit amounts in Tax Planning ↓</a>');
    const methods=['Financial data','Structured inputs','2025 rules','Calculation','Validation','AI interpretation','Workpapers'];
    const explain=['Synthetic documents and manually entered records stay local.','Confirm each source, period and account before analysis.','The 2025 federal rule set is pinned. IRS references for Northstar were checked December 17, 2026.','Python uses decimal arithmetic for each supported treatment.','Independent checks compare the income bridge to deductions. The original release passed 127 local regression tests.','The optional Agent Skill can explain results in a separate environment. This page uses written explanations and makes no AI requests.','Download draft schedules with formula checks, evidence requests and source references.'];
    function flow(i){menu('flow',methods,i,'data-method');$('explain').textContent=explain[i]}
    flow(0);
    const paths=['Upload documents','Enter financial statements','Start a tax engagement','Individual or Schedule C case','Open Northstar','Saved projects'];
    put('paths',paths.map((l,i)=>btn(l+' <span>↗</span>','data-path="'+i+'"')).join(''));
    const choose=()=>{$('choose').showModal()};
    $('start').onclick=$('launchTop').onclick=$('lastStart').onclick=choose;
    $('tour').onclick=null;
    $('hamb').onclick=()=>{$('hamb').setAttribute('aria-expanded',String($('links').classList.toggle('expanded')))};
    async function openStar(where){
      if(p&&!confirm('Replace the active workspace with a copy of this example? Unsaved changes will be lost.'))return;
      await startEngine();leave();$('lab').hidden=false;$('home').hidden=true;$('workspace').hidden=true;
      await apply(structuredClone(x.project),where);
    }
    document.addEventListener('click',async e=>{
      const el=e.target.closest('button,a');if(!el)return;
      const a=el.dataset;
      if(el.closest('#links')){$('links').classList.remove('expanded');$('hamb').setAttribute('aria-expanded','false');if($('home').hidden)leave()}
      if(el.matches('.close')||el.closest('#scope a'))el.closest('dialog').close();
      if('scope' in a)$('scope').showModal();
      if('view' in a){stageIndex=+a.view;explorer();$('stageList').children[stageIndex].focus({preventScroll:true})}
      if('type' in a){entityIndex=+a.type;entity();$('entityList').children[entityIndex].focus({preventScroll:true})}
      if('method' in a){flow(+a.method);$('flow').children[+a.method].focus({preventScroll:true})}
      if('plan' in a)compute(plans[a.plan].values);
      if('remove' in a){plans.splice(+a.remove,1);results()}
      if('project' in a)openStar(a.project);
      if('path' in a){
        $('choose').close();
        if(a.path==='4')return openStar('Overview');
        if(a.path==='3'){if(!$('lab').hidden)leave();await startEngine();return visit('FIC-V3-01','Documents & intake')}
        return enter(false,['Sources','Financial statements','Settings',null,null,'Saved projects'][a.path]);
      }
      if(a.file){
        const status=el.parentNode.querySelector('.filemsg');
        status.textContent='Preparing report…';
        try{
          const original=!!el.closest('#story');
          const res=await api('/lab/star/'+a.file,{values:(original?base:x).values,flags:base.flags,plans:original?[]:plans.map(y=>y.values),sheet:a.one?document.querySelector('#workPreview select').value:null});
          const link=document.createElement('a');link.href=URL.createObjectURL(await res.blob());link.download='Northstar-2025.'+a.file;link.click();setTimeout(()=>URL.revokeObjectURL(link.href),30000);
          status.textContent='Draft generated · '+(original?'Original example':'Applied inputs');
        }catch(err){status.textContent=err.message}
      }
    });
    new IntersectionObserver(es=>es.forEach(e=>e.target.classList.toggle('seen',e.isIntersecting))).observe($('closing'));
  }
  const explainRoot=$('explanation');
  function inspect(title){
    explainRoot.replaceChildren();node(explainRoot,'h2',title);
    if(!$('inspector').open)$('inspector').showModal();
    return explainRoot;
  }
  function reviewTransfer(audit){
    const box=inspect('AuditGuard transfer');
    const report=audit.report,conf=audit.confirmation;
    node(box,'p',report.company+' · '+report.period.join(' to '));
    for(const [key,title] of [['unadjusted_tb','Original'],['adjusted_tb','Adjusted']]){
      node(box,'h3',title+' trial balance');
      table(box,['Account','Class','Debit','Credit'],report[key].map(v=>[v.account,v.classification,v.debit,v.credit]));
    }
    table(box,['Proposal','Evidence','Account','Debit','Credit'],report.adjustments.map(v=>[v.id,v.finding_id,v.account,v.debit,v.credit]));
    node(box,'p',audit.assumptions.join(' · ')+' · Payments '+conf.estimated_payments);
    for(const [name,v] of Object.entries(conf.tax_account_mapping))node(box,'p',name+' → '+v.category+' · '+v.evidence);
    node(box,'p','Review deferred revenue timing and expense deductibility separately. This opens a new project. Save active changes first.');
    const checks=['Accept every listed accounting adjustment for this exercise.','Independently confirm the proposed tax classifications and evidence.','Confirm payments, calendar period and limited scope.'].map(l=>check(box,l,false));
    const error=node(box,'p');
    action(box,'Create reconciled project',async()=>{
      try{
        const proj=await call('transfer',{audit,approvals:checks.map(f=>f.checked)});
        await apply(proj,'Tax analysis');
        if(p===proj)$('inspector').close();else error.textContent=$('feedback').textContent;
      }catch(e){error.textContent=e.message}
    },'primary');
  }
  function inspectTax(d){
    const obj=d.tax,b=inspect('Synthetic document review');
    if((p.taxTemplates||[]).some(t=>t.id===obj.document.id))return node(b,'p','Conflicting document identifier. Check the previous source.');
    node(b,'p',obj.client+' · '+obj.document.id+' · '+obj.document.type+' · 2025');
    const fields=obj.provenance.map(v=>input(b,v.location+' · '+v.field+' · extracted '+v.original,v.amount));
    node(b,'p','This source register is separate from business income. Use the individual case library for supported return calculations.');
    action(b,'Confirm source register',async()=>{
      if(fields.some(f=>!/^\d+(\.\d{1,2})?$/.test(f.value)))return node(b,'p','Enter nonnegative amounts with at most two decimals.');
      await edit(z=>{(z.hashes??=[]).push(d.digest);(z.taxTemplates??=[]).push({id:obj.document.id,source:obj.provenance,corrected:fields.map(f=>f.value)})},page,'Reviewed '+obj.document.id);
      $('inspector').close();
    });
  }
  function inspectCalc(index){
    const box=inspect('Calculation trail');
    node(box,'p',p.name+' · '+p.year+' · '+r.trace.revision+' · Applied amounts only');
    const visited=new Set(),wanted=new Set();
    function show(s){
      if(visited.has(s.name))return;
      visited.add(s.name);
      node(box,'h3',s.name+'   '+(s.result==null?'Unavailable':fmt(s.result)));
      node(box,'p',s.status+' · '+s.formula);
      if(s.rule)showRule(box,s.rule);
      for(const parent of s.parents){
        if(typeof parent==='number')wanted.add(parent);
        else show(r.trace.steps.find(t=>t.name===parent));
      }
    }
    show(r.trace.steps[index]);
    node(box,'h3','Source records');
    table(box,['Reference','Item','Original','Applied','Review'],p.rows.filter(v=>wanted.has(v.cat)).map(v=>[v.ref,v.label,v.raw??v.value,v.value,v.decision||(v.accepted?'Confirmed':'Needs documentation')]));
    if(p.entries.length)table(box,['Journal','Description','Type','Amount','Active'],p.entries.map(j=>[j.ref,j.memo,j.kind,j.debit,j.active]));
    node(box,'p',p.notes||'Needs documentation');
    node(box,'p','Unlisted optional categories require explicit zero confirmation in Settings. Separate evidence is required for each supplied difference.');
  }
  function enhance(id){
    if([0,5,8,17].includes(id)){
      const section=chunk('Calculation trail',r.trace.status+' · '+r.trace.revision+' · '+p.rows.filter(v=>v.accepted).length+' of '+p.rows.length+' records confirmed · '+r.issues.length+' items to review');
      if(id===0)root.prepend(section);
      const grid=node(section,'div',undefined,'trail');
      r.trace.steps.forEach((v,i)=>{
        if(i===7&&r.current[4]==null)return;
        const b=action(grid,v.name,()=>inspectCalc(i));
        node(b,'strong',v.result==null?'Review ↗':fmt(v.result)+' ↗');
      });
      if(id===0)link(section,'View PDF and Excel reports',()=>to('Reports'));
    }
    if(id===10){
      const section=chunk('US federal • 2025.2','Calendar 2025 only. A missing verification date requires further research.');
      call('rules',{year:p.year,jur:p.jur}).then(data=>Object.values(data.rules).forEach(v=>showRule(section,v.id))).catch(e=>node(section,'p',e.message))
    }
    if(id===1){
      if(p.audit)node(root,'p','AuditGuard • Original evidence retained. Subsequent tax edits apply only to this project.');
      for(const doc of p.taxTemplates||[])table(root,['Document','Location','Field','Extracted','Reviewed'],doc.source.map((v,i)=>[doc.id,v.location,v.field,v.original,doc.corrected[i]]));
    }
    if(id===8){
      const section=chunk('Reviewer notes','Fictional questions only. No personal details.');
      const note=input(section,'Question or follow-up');
      action(section,'Add note',()=>{if(note.value.trim())edit(z=>(z.reviewerNotes??=[]).push(note.value.trim()),page,'Added reviewer note')});
      for(const line of p.reviewerNotes||[])node(section,'p',line);
    }
    if(id===13){
      const box=chunk('Project backup','Export a plain JSON copy of this applied fictional project. Downloads are outside browser storage.');
      action(box,'Download backup',()=>{
        const link=make('a');link.href=URL.createObjectURL(new Blob([JSON.stringify({schema:'TG-BACKUP/1',synthetic:true,project:p})],{type:'application/json'}));link.download='FIC-project.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),5000)
      });
    }
  }
  $('privacy').onclick=()=>{
    const b=inspect('Privacy and storage');
    node(b,'p','Fictional records only. Calculations run locally. Cases stay in memory until reload. Explicitly saved projects are unencrypted and visible to this browser profile. Downloads and backups stay on disk.');
    action(b,'Clear TaxGuard data and reload',()=>{if(confirm('Delete all TaxGuard projects and unsaved progress in this browser?')){for(const key of ['tg-projects','tg-theme','taxguard-demo-v1'])localStorage.removeItem(key);location.reload()}});
  };
  setup();
  const tourStart=btn('Open financial statements ↗','data-project="Financial statements"');
  $('books').querySelector('.insight').insertAdjacentHTML('afterend',tourStart);
  $('methodology').insertAdjacentHTML('beforeend','<details><summary>Release notes · Educational edition</summary><p>Versioned federal rules, calculation trails, reviewable accounting transfers and a temporary case workspace. The local parser supports limited synthetic templates. It cannot reliably identify all personal information. Never upload real records.</p></details>');



  const watch=new IntersectionObserver(items=>{if(items.some(i=>i.isIntersecting)){watch.disconnect();startEngine().catch(e=>$("runtime").textContent=e.message)}});watch.observe($("cases"));
})();

