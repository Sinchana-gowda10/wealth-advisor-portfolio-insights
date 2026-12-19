/* Portfolio Insights - static single-page app over precomputed data (window.APP_DATA).
   Routes: #/overview  #/alerts  #/household/<id>  #/proposal/<id>  #/help  #/help/<slug>  #/glossary */
(function () {
  "use strict";
  var D = window.APP_DATA, G = window.GLOSSARY, ARTICLES = window.HELP_ARTICLES, STEPS = window.TOUR_STEPS;
  var CLASSES = ["Equity", "Fixed Income", "Alternatives", "Cash"];
  var COLORS = { s1: "#257de0", s2: "#f47230", over: "#ec4647", under: "#257de0", inband: "#b9b9b9", text: "#191919", text2: "#5c5c5c", grid: "#eeeeee" };
  var byId = {}; D.households.forEach(function (h) { byId[h.id] = h; });
  var advisorName = {}; D.advisors.forEach(function (a) { advisorName[a.id] = a.name; });
  var app = document.getElementById("app");
  window.MWP_EVENTS = [];

  // ------------------------------------------------------------ state
  var state = {
    advisor: localStorage.getItem("mwp_advisor") || "ALL",
    threshold: parseFloat(localStorage.getItem("mwp_threshold")) || D.meta.default_threshold * 100
  };
  function track(name, props) { window.MWP_EVENTS.push({ name: name, t: Date.now(), props: props || {} }); }

  // ------------------------------------------------------------ formatting
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function money(v) {
    var a = Math.abs(v);
    if (a >= 1e9) return "$" + (v / 1e9).toFixed(2) + "B";
    if (a >= 1e6) return "$" + (v / 1e6).toFixed(1) + "M";
    if (a >= 1e3) return "$" + (v / 1e3).toFixed(0) + "k";
    return "$" + v.toFixed(0);
  }
  function usd(v) { return "$" + v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  // fixed(): toFixed without "-0.0" for values that round to zero (KI found in UI testing)
  function fixed(x, d) { var s = x.toFixed(d); return parseFloat(s) === 0 ? (0).toFixed(d) : s; }
  function pct(v, d) { return v === null || v === undefined ? "n/a" : fixed(v * 100, d === undefined ? 1 : d) + "%"; }
  function spct(v) { var s = fixed(v * 100, 1); return (parseFloat(s) > 0 ? "+" : "") + s + "%"; }
  function pp(v) { var s = fixed(v * 100, 1); return (parseFloat(s) > 0 ? "+" : "") + s + " pp"; }
  function tip(key) {
    var g = G[key];
    return '<span class="term" tabindex="0" role="button" data-term="' + key + '" aria-label="Definition: ' + esc(g.term) + '">?</span>';
  }

  // ------------------------------------------------------------ domain helpers
  function thr() { return state.threshold / 100; }
  function alertsFor(h, t) {
    t = t === undefined ? thr() : t;
    return CLASSES.filter(function (c) { return Math.abs(h.drift[c]) > t + 1e-12; });
  }
  function largest(h) {
    var best = CLASSES[0];
    CLASSES.forEach(function (c) { if (Math.abs(h.drift[c]) > Math.abs(h.drift[best])) best = c; });
    return best;
  }
  function book() {
    return D.households.filter(function (h) { return state.advisor === "ALL" || h.advisor_id === state.advisor; });
  }
  function alertList() {
    return book().filter(function (h) { return alertsFor(h).length > 0; })
      .sort(function (a, b) { return b.max_drift - a.max_drift; });
  }
  function median(arr) {
    if (!arr.length) return null;
    var s = arr.slice().sort(function (a, b) { return a - b; }), m = Math.floor(s.length / 2);
    return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
  }
  function growth(monthly) {
    var v = [100]; monthly.forEach(function (r) { v.push(v[v.length - 1] * (1 + r)); }); return v;
  }
  function inceptionDates() { return ["2023-11-30"].concat(D.meta.dates); }

  // ------------------------------------------------------------ charts
  var BASE_LAYOUT = {
    margin: { l: 48, r: 16, t: 8, b: 36 }, paper_bgcolor: "#ffffff", plot_bgcolor: "#ffffff",
    font: { family: "-apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif", size: 12, color: COLORS.text },
    xaxis: { gridcolor: COLORS.grid, linecolor: "#cccccc", zeroline: false },
    yaxis: { gridcolor: COLORS.grid, linecolor: "#cccccc", zeroline: false },
    hoverlabel: { bgcolor: "#191919", font: { color: "#ffffff" } }, showlegend: false, bargap: 0.35
  };
  function layout(extra) { return Object.assign(JSON.parse(JSON.stringify(BASE_LAYOUT)), extra || {}); }
  var CFG = { displayModeBar: false, responsive: true };
  function plot(id, data, lay) { if (window.Plotly) window.Plotly.newPlot(id, data, layout(lay), CFG); }

  // ------------------------------------------------------------ views
  function kpi(label, key, value, note, testid) {
    return '<div class="card kpi" data-testid="' + testid + '"><div class="label">' + label + " " + tip(key) +
      '</div><div class="value">' + value + "</div>" + (note ? '<div class="note">' + note + "</div>" : "") + "</div>";
  }

  function viewOverview() {
    var hs = book(), al = alertList();
    var aum = hs.reduce(function (s, h) { return s + h.aum; }, 0);
    var accts = hs.reduce(function (s, h) { return s + h.accounts.length; }, 0);
    var med1y = median(hs.map(function (h) { return h.returns["1Y"]; }));
    var who = state.advisor === "ALL" ? "All advisors" : advisorName[state.advisor];
    var html = '<h1>Book overview</h1><p class="sub">' + esc(who) + " &middot; data as of " + D.meta.as_of + "</p>" +
      '<div class="grid kpis" id="kpis">' +
      kpi("AUM", "aum", money(aum), hs.length + " households", "kpi-aum") +
      kpi("Households", "household", hs.length.toLocaleString(), "across " + accts.toLocaleString() + " accounts", "kpi-households") +
      kpi("Accounts", "accounts", accts.toLocaleString(), "taxable and retirement", "kpi-accounts") +
      kpi("Households with drift alerts", "drift-alert", '<span data-testid="alert-count">' + al.length + "</span>",
          "threshold " + state.threshold.toFixed(1) + " pp &middot; " + pct(hs.length ? al.length / hs.length : 0, 0) + " of book", "kpi-alerts") +
      kpi("Median 1Y return", "return-1y", pct(med1y), "benchmark " + pct(D.benchmark.returns["1Y"]), "kpi-1y") +
      "</div>" +
      '<div class="grid two">' +
      '<div class="card"><h2>AUM by model portfolio ' + tip("model-portfolio") + '</h2><div id="ch-model" class="chart"></div></div>' +
      '<div class="card"><h2>Households by largest drift ' + tip("drift") + '</h2><div id="ch-drift" class="chart"></div></div>' +
      "</div>" +
      '<div class="card" style="margin-top:16px"><div class="toolbar"><h2 style="margin:0">Top drift alerts ' + tip("drift-alert") + "</h2>" +
      '<span class="spacer"></span><a class="btn" href="#/alerts">View all ' + al.length + " alerts</a></div>" +
      alertTable(al.slice(0, 8)) + "</div>" +
      '<div class="card" style="margin-top:16px"><div class="toolbar"><h2 style="margin:0">Households</h2><span class="spacer"></span>' +
      '<input type="search" id="hh-search" placeholder="Search household or ID" aria-label="Search households"></div>' +
      '<div class="table-wrap" id="hh-table"></div></div>';
    app.innerHTML = html;

    var models = ["Conservative", "Balanced", "Growth"];
    var mAum = models.map(function (m) { return hs.filter(function (h) { return h.model === m; }).reduce(function (s, h) { return s + h.aum; }, 0); });
    plot("ch-model", [{ type: "bar", x: models, y: mAum, marker: { color: COLORS.s1 },
      text: mAum.map(money), textposition: "outside", cliponaxis: false,
      hovertemplate: "%{x}<br>AUM %{text}<extra></extra>" }], { yaxis: { gridcolor: COLORS.grid, tickprefix: "$", tickformat: ".2s" } });
    var drifts = hs.map(function (h) { return h.max_drift * 100; });
    plot("ch-drift", [{ type: "histogram", x: drifts, xbins: { start: 0, end: 30, size: 1 }, marker: { color: COLORS.s1, line: { color: "#fff", width: 1 } },
      hovertemplate: "%{x} pp<br>%{y} households<extra></extra>" }],
      { xaxis: { title: { text: "Largest asset-class drift (pp)" }, gridcolor: COLORS.grid }, yaxis: { title: { text: "Households" }, gridcolor: COLORS.grid },
        shapes: [{ type: "line", x0: state.threshold, x1: state.threshold, yref: "paper", y0: 0, y1: 1, line: { color: COLORS.text, dash: "dash", width: 1 } }],
        annotations: [{ x: state.threshold, yref: "paper", y: 1, text: "threshold " + state.threshold + " pp", showarrow: false, xanchor: "left", xshift: 4, font: { size: 11 } }] });

    var search = document.getElementById("hh-search");
    function renderTable() {
      var q = search.value.trim().toLowerCase();
      var rows = hs.filter(function (h) { return !q || h.name.toLowerCase().indexOf(q) >= 0 || h.id.toLowerCase().indexOf(q) >= 0; })
        .sort(function (a, b) { return b.aum - a.aum; });
      var shown = rows.slice(0, 50);
      document.getElementById("hh-table").innerHTML = '<table data-testid="household-table"><thead><tr><th>Household</th><th>Advisor</th><th>Model</th>' +
        '<th class="num">AUM</th><th class="num">1Y</th><th class="num">Largest drift</th><th>Status</th></tr></thead><tbody>' +
        shown.map(function (h) {
          var a = alertsFor(h);
          return '<tr><td><a href="#/household/' + h.id + '">' + esc(h.name) + "</a> <small>" + h.id + "</small></td><td>" + esc(advisorName[h.advisor_id]) +
            "</td><td>" + h.model + '</td><td class="num">' + money(h.aum) + '</td><td class="num">' + pct(h.returns["1Y"]) + '</td><td class="num">' +
            pp(h.drift[largest(h)]) + " " + largest(h) + "</td><td>" + (a.length ? '<span class="status alert">&#9888; Alert</span>' : '<span class="status ok">&#10003; In band</span>') + "</td></tr>";
        }).join("") + "</tbody></table>" + (rows.length > 50 ? '<p class="sub">Showing 50 of ' + rows.length + ". Refine the search to find others.</p>" : "") +
        (rows.length === 0 ? '<p class="empty">No households match.</p>' : "");
    }
    search.addEventListener("input", renderTable);
    renderTable();
  }

  function alertTable(list) {
    if (!list.length) return '<p class="empty" data-testid="no-alerts">No households are outside the band at this threshold.</p>';
    return '<div class="table-wrap"><table data-testid="alert-table"><thead><tr><th>Household</th><th>Advisor</th><th>Model</th><th class="num">AUM</th>' +
      '<th class="num">Largest drift</th><th>Classes outside band</th><th></th></tr></thead><tbody>' +
      list.map(function (h) {
        var c = largest(h);
        return '<tr data-household="' + h.id + '"><td><a href="#/household/' + h.id + '">' + esc(h.name) + "</a> <small>" + h.id + "</small></td><td>" +
          esc(advisorName[h.advisor_id]) + "</td><td>" + h.model + '</td><td class="num">' + money(h.aum) + '</td><td class="num"><b>' + pp(h.drift[c]) + "</b> " + c +
          "</td><td>" + alertsFor(h).map(function (k) { return '<span class="pill ' + (h.drift[k] > 0 ? "over" : "under") + '">' + k + " " + pp(h.drift[k]) + "</span>"; }).join("") +
          '</td><td><a class="btn primary" data-testid="create-proposal" href="#/proposal/' + h.id + '">Create proposal</a></td></tr>';
      }).join("") + "</tbody></table></div>";
  }

  function viewAlerts() {
    var al = alertList();
    track("alerts_view", { count: al.length });
    app.innerHTML = '<h1>Drift alerts ' + tip("drift-alert") + '</h1><p class="sub">Households whose drift in any asset class is larger than the threshold, largest first.</p>' +
      '<div class="card"><div class="toolbar"><label>Threshold (pp) ' + tip("drift-threshold") +
      ' <input type="number" id="threshold" min="0.5" max="30" step="0.5" value="' + state.threshold + '" style="width:80px"></label>' +
      '<span><b data-testid="alert-count">' + al.length + "</b> of " + book().length + " households alerting</span><span class=\"spacer\"></span>" +
      '<span class="legend"><span><i style="background:#fde8e8"></i>overweight</span><span><i style="background:#e3effc"></i>underweight</span></span></div>' +
      '<div id="alert-body">' + alertTable(al) + "</div></div>";
    document.getElementById("threshold").addEventListener("change", function (e) {
      var v = parseFloat(e.target.value);
      if (!(v > 0)) { e.target.value = state.threshold; return; }
      state.threshold = v; localStorage.setItem("mwp_threshold", String(v)); updateBadge(); viewAlerts();
    });
  }

  function dqBanner(h) {
    if (!h.dq.length && !h.unclassified) return "";
    return '<div class="banner" role="alert" data-testid="dq-banner"><b>&#9888; Data-quality warning</b> ' + tip("data-quality") +
      "<ul>" + h.dq.map(function (m) { return "<li>" + esc(m) + "</li>"; }).join("") +
      (h.unclassified ? "<li>Unclassified holdings worth " + usd(h.unclassified) + " are excluded from drift and trades.</li>" : "") + "</ul></div>";
  }

  function viewHousehold(id) {
    var h = byId[id];
    if (!h) { app.innerHTML = '<p class="empty">Household ' + esc(id) + " not found.</p>"; return; }
    var a = alertsFor(h), B = D.benchmark;
    var rows = [["1M", "return-1m", "1M"], ["YTD", "ytd", "YTD"], ["1Y", "return-1y", "1Y"], ["Since inception (cumulative)", "since-inception", "SI_cumulative"], ["Since inception (annualised)", "since-inception", "SI_annualized"]];
    app.innerHTML = '<p><a href="#/overview">&larr; Book overview</a></p>' +
      '<div class="toolbar"><div><h1>' + esc(h.name) + ' <small style="color:#5c5c5c;font-weight:400">' + h.id + "</small></h1>" +
      '<p class="sub" style="margin:0">' + esc(advisorName[h.advisor_id]) + " &middot; " + h.model + " model " + tip("model-portfolio") + " &middot; " + h.accounts.length + " accounts</p></div>" +
      '<span class="spacer"></span>' + (a.length ? '<span class="status alert" data-testid="hh-status">&#9888; Drift alert: ' + a.join(", ") + "</span>" : '<span class="status ok" data-testid="hh-status">&#10003; Within ' + state.threshold + " pp band</span>") +
      '<a class="btn primary" data-testid="create-proposal" href="#/proposal/' + h.id + '">Create rebalance proposal</a></div>' +
      dqBanner(h) +
      '<div class="grid kpis">' +
      kpi("AUM", "aum", money(h.aum), "", "kpi-aum") +
      kpi("1Y return (TWR)", "twr", pct(h.returns["1Y"]), "benchmark " + pct(B.returns["1Y"]), "kpi-1y") +
      kpi("Volatility", "volatility", pct(h.volatility), "benchmark " + pct(B.volatility), "kpi-vol") +
      kpi("Max drawdown", "max-drawdown", pct(h.max_drawdown), "benchmark " + pct(B.max_drawdown), "kpi-mdd") +
      kpi("Sharpe ratio", "sharpe", h.sharpe.toFixed(2), "benchmark " + B.sharpe.toFixed(2), "kpi-sharpe") +
      kpi("Top-10 concentration", "concentration", pct(h.top10_share), "of household value", "kpi-conc") +
      kpi("Income yield", "income-yield", pct(h.income_yield, 2), "estimated, annual", "kpi-yield") +
      "</div>" +
      '<div class="grid two">' +
      '<div class="card"><h2>Allocation vs model ' + tip("asset-allocation") + '</h2><div class="legend"><span><i style="background:' + COLORS.s1 + '"></i>Current</span><span><i style="background:' + COLORS.s2 + '"></i>Target</span></div><div id="ch-alloc" class="chart"></div></div>' +
      '<div class="card"><h2>Drift by asset class ' + tip("drift") + '</h2><div class="legend"><span><i style="background:' + COLORS.over + '"></i>Overweight, outside band</span><span><i style="background:' + COLORS.under + '"></i>Underweight, outside band</span><span><i style="background:' + COLORS.inband + '"></i>Within band</span></div><div id="ch-drift" class="chart"></div></div>' +
      '<div class="card"><h2>Growth of $100 vs benchmark ' + tip("benchmark") + '</h2><div class="legend"><span><i style="background:' + COLORS.s1 + '"></i>Household (TWR)</span><span><i style="background:' + COLORS.s2 + '"></i>' + esc(D.meta.benchmark_name) + '</span></div><div id="ch-perf" class="chart"></div></div>' +
      '<div class="card"><h2>Performance ' + tip("twr") + '</h2><table data-testid="perf-table"><thead><tr><th>Period</th><th class="num">Household</th><th class="num">Benchmark</th><th class="num">Difference</th></tr></thead><tbody>' +
      rows.map(function (r) { return "<tr><td>" + r[0] + " " + tip(r[1]) + '</td><td class="num">' + pct(h.returns[r[2]]) + '</td><td class="num">' + pct(B.returns[r[2]]) + '</td><td class="num">' + spct(h.returns[r[2]] - B.returns[r[2]]) + "</td></tr>"; }).join("") +
      "</tbody></table></div>" +
      "</div>" +
      '<div class="grid two" style="margin-top:16px">' +
      '<div class="card"><h2>Top 10 holdings ' + tip("concentration") + '</h2><div class="table-wrap"><table data-testid="top-holdings"><thead><tr><th>Security</th><th>Asset class</th><th class="num">Value</th><th class="num">Weight</th></tr></thead><tbody>' +
      h.top10.map(function (t) { return "<tr><td>" + esc(t.name) + "</td><td>" + t.asset_class + '</td><td class="num">' + usd(t.value) + '</td><td class="num">' + pct(t.weight) + "</td></tr>"; }).join("") +
      "</tbody></table></div></div>" +
      '<div class="card"><h2>Accounts ' + tip("accounts") + '</h2><table data-testid="accounts"><thead><tr><th>Account</th><th>Type</th><th>Registration</th><th class="num">Value</th></tr></thead><tbody>' +
      h.accounts.map(function (x) { return "<tr><td>" + x.id + "</td><td>" + x.type + "</td><td>" + x.registration + '</td><td class="num">' + usd(x.value) + "</td></tr>"; }).join("") +
      "</tbody></table></div></div>";

    plot("ch-alloc", [
      { type: "bar", name: "Current", x: CLASSES, y: CLASSES.map(function (c) { return h.allocation[c] * 100; }), marker: { color: COLORS.s1 }, hovertemplate: "%{x}<br>Current %{y:.1f}%<extra></extra>" },
      { type: "bar", name: "Target", x: CLASSES, y: CLASSES.map(function (c) { return h.target[c] * 100; }), marker: { color: COLORS.s2 }, hovertemplate: "%{x}<br>Target %{y:.1f}%<extra></extra>" }
    ], { barmode: "group", bargroupgap: 0.08, yaxis: { ticksuffix: "%", gridcolor: COLORS.grid, rangemode: "tozero" } });
    var t = state.threshold;
    plot("ch-drift", [{ type: "bar", x: CLASSES, y: CLASSES.map(function (c) { return h.drift[c] * 100; }),
      marker: { color: CLASSES.map(function (c) { var d = h.drift[c] * 100; return Math.abs(d) <= t + 1e-9 ? COLORS.inband : (d > 0 ? COLORS.over : COLORS.under); }) },
      hovertemplate: "%{x}<br>%{y:+.1f} pp<extra></extra>" }],
      { yaxis: { ticksuffix: " pp", gridcolor: COLORS.grid, zeroline: true, zerolinecolor: "#999" },
        shapes: [t, -t].map(function (y) { return { type: "line", xref: "paper", x0: 0, x1: 1, y0: y, y1: y, line: { color: COLORS.text2, dash: "dash", width: 1 } }; }) });
    var dates = inceptionDates();
    plot("ch-perf", [
      { type: "scatter", mode: "lines", name: "Household", x: dates, y: growth(h.monthly), line: { color: COLORS.s1, width: 2 }, hovertemplate: "Household $%{y:.2f}<extra></extra>" },
      { type: "scatter", mode: "lines", name: "Benchmark", x: dates, y: growth(B.monthly), line: { color: COLORS.s2, width: 2 }, hovertemplate: "Benchmark $%{y:.2f}<extra></extra>" }
    ], { hovermode: "x unified", yaxis: { tickprefix: "$", gridcolor: COLORS.grid } });
  }

  // ------------------------------------------------------------ proposal
  function proposalModel(h) {
    var mapped = h.aum - h.unclassified;
    var cur = {}, after = {};
    CLASSES.forEach(function (c) { cur[c] = h.allocation[c] * h.aum; after[c] = cur[c]; });
    var buys = 0, sells = 0;
    h.trades.forEach(function (tr) {
      var amt = tr[5], c = tr[3];
      if (tr[4] === "Buy") { after[c] += amt; buys += amt; } else { after[c] -= amt; sells += amt; }
    });
    var rows = CLASSES.map(function (c) {
      return { cls: c, current: cur[c] / mapped, target: h.target[c], drift: cur[c] / mapped - h.target[c], after: after[c] / mapped };
    });
    var byAcc = {};
    h.trades.forEach(function (tr) { (byAcc[tr[0]] = byAcc[tr[0]] || []).push(tr); });
    return { rows: rows, buys: buys, sells: sells, byAcc: byAcc, mapped: mapped };
  }

  function proposalBody(h, P) {
    var a = alertsFor(h);
    var accType = {}; h.accounts.forEach(function (x) { accType[x.id] = x.type + " - " + x.registration; });
    return '<h1>Rebalance proposal</h1>' +
      '<div class="meta"><div><small>Prepared for</small><b>' + esc(h.name) + "</b> (" + h.id + ")</div><div><small>Advisor</small>" + esc(advisorName[h.advisor_id]) +
      "</div><div><small>Model portfolio</small>" + h.model + "</div><div><small>Valuation date</small>" + D.meta.as_of + "</div><div><small>Household value</small>" + usd(h.aum) + "</div></div>" +
      "<p>" + (a.length ? "This household has drifted more than " + state.threshold + " pp from its model in: <b>" + a.join(", ") + "</b>. The trades below bring every asset class back to its target."
        : "This household is within the " + state.threshold + " pp band. The trades below would bring it exactly to target.") + "</p>" +
      "<h2>Current vs target allocation</h2>" +
      '<table data-testid="proposal-allocation"><thead><tr><th>Asset class</th><th class="num">Current</th><th class="num">Target</th><th class="num">Drift</th><th class="num">After trades</th></tr></thead><tbody>' +
      P.rows.map(function (r) { return "<tr><td>" + r.cls + '</td><td class="num">' + pct(r.current) + '</td><td class="num">' + pct(r.target) + '</td><td class="num">' + pp(r.drift) + '</td><td class="num">' + pct(r.after) + "</td></tr>"; }).join("") +
      "</tbody></table>" +
      '<h2 style="margin-top:20px">Suggested trades</h2>' +
      (h.trades.length ? Object.keys(P.byAcc).sort().map(function (acc) {
        return '<h3 style="font-size:14px;margin:14px 0 6px">Account ' + acc + " <small style=\"color:#5c5c5c\">(" + esc(accType[acc] || "") + ")</small></h3>" +
          '<table class="trades"><thead><tr><th>Action</th><th>Security</th><th>Asset class</th><th class="num">Amount</th><th class="num">Est. quantity</th><th class="num">Price</th></tr></thead><tbody>' +
          P.byAcc[acc].map(function (tr) {
            return '<tr data-testid="trade-row"><td class="' + tr[4].toLowerCase() + '">' + tr[4] + "</td><td>" + esc(tr[2] || tr[1]) + "</td><td>" + tr[3] + '</td><td class="num">' + usd(tr[5]) + '</td><td class="num">' + tr[6].toLocaleString("en-US", { maximumFractionDigits: 4 }) + '</td><td class="num">' + usd(tr[7]) + "</td></tr>";
          }).join("") + "</tbody></table>";
      }).join("") : '<p class="empty">No trades needed.</p>') +
      '<p style="margin-top:14px"><b>Total buys:</b> <span data-testid="total-buys">' + usd(P.buys) + "</span> &nbsp; <b>Total sells:</b> <span data-testid=\"total-sells\">" + usd(P.sells) +
      "</span> &nbsp; <b>Trades:</b> " + h.trades.length + "</p>" +
      (h.dq.length || h.unclassified ? '<p class="banner">Data-quality note: ' + h.dq.map(esc).join("; ") + (h.unclassified ? (h.dq.length ? "; " : "") + "unclassified holdings of " + usd(h.unclassified) + " are not included." : "") + "</p>" : "") +
      '<p class="disclaimer">Prepared from synthetic data on a fictional platform for demonstration. Suggested trades are pre-tax, use month-end prices and exclude trades under $' +
      D.meta.min_trade.toFixed(0) + ". They are a recommendation for advisor review, not an order.</p>";
  }

  function standaloneHtml(h, P) {
    var css = "body{font-family:Segoe UI,Helvetica,Arial,sans-serif;color:#191919;max-width:900px;margin:32px auto;padding:0 24px;font-size:14px}" +
      "table{width:100%;border-collapse:collapse;margin-bottom:8px}th,td{text-align:left;padding:6px 8px;border-bottom:1px solid #e3e5e8}th{font-size:12px;color:#5c5c5c}" +
      ".num{text-align:right}.meta{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.meta div{background:#f6f7f9;padding:8px;border-radius:6px}.meta small{display:block;color:#5c5c5c}" +
      ".buy{color:#006c10;font-weight:600}.sell{color:#a32021;font-weight:600}.disclaimer{color:#5c5c5c;font-size:12px}.banner{background:#fff8e6;padding:8px;border-radius:6px}.empty{color:#5c5c5c}";
    return "<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>Rebalance proposal " + h.id + "</title><style>" + css + "</style></head><body>" +
      '<p style="color:#5c5c5c">Meridian Wealth Platform (fictional)</p>' + proposalBody(h, P) + "</body></html>";
  }

  function viewProposal(id) {
    var h = byId[id];
    if (!h) { app.innerHTML = '<p class="empty">Household ' + esc(id) + " not found.</p>"; return; }
    var P = proposalModel(h);
    track("proposal_opened", { household: id, trades: h.trades.length });
    app.innerHTML = '<div class="toolbar no-print"><a href="#/household/' + h.id + '">&larr; Back to household</a><span class="spacer"></span>' +
      '<button type="button" id="btn-download" class="primary">Download proposal (HTML)</button>' +
      '<button type="button" id="btn-print">Print / Save as PDF</button> ' + tip("proposal") + "</div>" +
      '<div class="proposal-doc" data-testid="proposal">' + proposalBody(h, P) + "</div>";
    document.getElementById("btn-download").addEventListener("click", function () {
      var blob = new Blob([standaloneHtml(h, P)], { type: "text/html" });
      var a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "proposal_" + h.id + "_" + D.meta.as_of + ".html";
      document.body.appendChild(a); a.click(); a.remove();
      track("proposal_downloaded", { household: id });
    });
    document.getElementById("btn-print").addEventListener("click", function () { track("proposal_printed", { household: id }); window.print(); });
  }

  // ------------------------------------------------------------ help
  function viewHelp(slug) {
    if (slug) {
      var art = ARTICLES.filter(function (a) { return a.slug === slug; })[0];
      if (!art) { app.innerHTML = '<p class="empty">Article not found. <a href="#/help">Back to Help Center</a></p>'; return; }
      app.innerHTML = '<p><a href="#/help">&larr; Help Center</a></p><article class="card" data-testid="help-article"><h1>' + art.title + '</h1><p class="sub">' + art.summary +
        "</p><ol>" + art.steps.map(function (s) { return "<li>" + s + "</li>"; }).join("") + "</ol></article>";
      return;
    }
    app.innerHTML = '<div class="toolbar"><div><h1>Help Center</h1><p class="sub" style="margin:0">How-to guides for drift alerts, proposals and metrics.</p></div><span class="spacer"></span>' +
      '<button type="button" id="restart-tour">Restart tour</button><a class="btn" href="#/glossary">Open glossary</a></div>' +
      '<div class="help-list" data-testid="help-list">' + ARTICLES.map(function (a) {
        return '<a href="#/help/' + a.slug + '"><div class="card"><h2>' + a.title + '</h2><p class="sub" style="margin:0">' + a.summary + "</p></div></a>";
      }).join("") + "</div>";
    document.getElementById("restart-tour").addEventListener("click", function () { location.hash = "#/overview"; setTimeout(function () { startTour(true); }, 50); });
  }

  function viewGlossary() {
    var keys = Object.keys(G).sort(function (a, b) { return G[a].term.localeCompare(G[b].term); });
    app.innerHTML = '<h1>Glossary</h1><p class="sub">' + keys.length + ' plain-English definitions. The same text appears when you hover a <span class="term">?</span>.</p>' +
      '<div class="card"><input type="search" id="glossary-search" placeholder="Search terms, e.g. drift" aria-label="Search glossary" style="width:100%;max-width:360px;margin-bottom:6px">' +
      '<dl class="glossary" data-testid="glossary">' + keys.map(function (k) {
        return '<div class="g-item" id="glossary-' + k + '" data-text="' + esc((G[k].term + " " + G[k].def).toLowerCase()) + '"><dt>' + esc(G[k].term) + "</dt><dd>" + esc(G[k].def) + "</dd></div>";
      }).join("") + '</dl><p class="empty" id="glossary-empty" hidden>No terms match.</p></div>';
    var input = document.getElementById("glossary-search");
    input.addEventListener("input", function () {
      var q = input.value.trim().toLowerCase(), n = 0;
      document.querySelectorAll(".g-item").forEach(function (el) { var ok = !q || el.getAttribute("data-text").indexOf(q) >= 0; el.hidden = !ok; if (ok) n++; });
      document.getElementById("glossary-empty").hidden = n > 0;
    });
  }

  // ------------------------------------------------------------ tooltips
  var tipEl = document.getElementById("tooltip");
  function showTip(el) {
    var g = G[el.getAttribute("data-term")]; if (!g) return;
    tipEl.innerHTML = "<b>" + esc(g.term) + "</b>" + esc(g.def);
    tipEl.hidden = false;
    var r = el.getBoundingClientRect(), w = tipEl.offsetWidth, hgt = tipEl.offsetHeight;
    var left = Math.min(Math.max(8, r.left + r.width / 2 - w / 2), window.innerWidth - w - 8);
    var top = r.bottom + 8; if (top + hgt > window.innerHeight - 8) top = r.top - hgt - 8;
    tipEl.style.left = left + "px"; tipEl.style.top = top + "px";
  }
  function hideTip() { tipEl.hidden = true; }
  document.addEventListener("mouseover", function (e) { var t = e.target.closest && e.target.closest(".term[data-term]"); if (t) showTip(t); });
  document.addEventListener("mouseout", function (e) { if (e.target.closest && e.target.closest(".term[data-term]")) hideTip(); });
  document.addEventListener("focusin", function (e) { if (e.target.matches && e.target.matches(".term[data-term]")) showTip(e.target); });
  document.addEventListener("focusout", function (e) { if (e.target.matches && e.target.matches(".term[data-term]")) hideTip(); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") { hideTip(); if (!document.getElementById("tour").hidden) endTour(); } });

  // ------------------------------------------------------------ tour
  var tour = document.getElementById("tour"), step = 0, lit = null;
  function startTour(force) {
    if (!force && localStorage.getItem("mwp_tour_done") === "1") return;
    step = 0; tour.hidden = false; renderStep();
  }
  function renderStep() {
    if (lit) { lit.classList.remove("tour-highlight"); lit = null; }
    var s = STEPS[step], card = tour.querySelector(".tour-card");
    document.getElementById("tour-title").textContent = s.title;
    document.getElementById("tour-text").textContent = s.text;
    document.getElementById("tour-progress").textContent = "Step " + (step + 1) + " of " + STEPS.length;
    document.getElementById("tour-back").disabled = step === 0;
    document.getElementById("tour-next").textContent = step === STEPS.length - 1 ? "Finish" : "Next";
    var target = s.target && document.querySelector(s.target);
    if (target) {
      lit = target; lit.classList.add("tour-highlight");
      var r = target.getBoundingClientRect();
      card.style.top = Math.min(r.bottom + 12, window.innerHeight - 200) + "px";
      card.style.left = Math.min(Math.max(12, r.left), window.innerWidth - 352) + "px";
      card.style.transform = "none";
    } else {
      card.style.top = "30%"; card.style.left = "50%"; card.style.transform = "translateX(-50%)";
    }
  }
  function endTour() { tour.hidden = true; if (lit) { lit.classList.remove("tour-highlight"); lit = null; } localStorage.setItem("mwp_tour_done", "1"); track("tour_closed", { step: step + 1 }); }
  document.getElementById("tour-next").addEventListener("click", function () { if (step < STEPS.length - 1) { step++; renderStep(); } else endTour(); });
  document.getElementById("tour-back").addEventListener("click", function () { if (step > 0) { step--; renderStep(); } });
  document.getElementById("tour-skip").addEventListener("click", endTour);

  // ------------------------------------------------------------ router
  function updateBadge() { document.getElementById("alert-badge").textContent = alertList().length || ""; }
  function route() {
    hideTip();
    var parts = (location.hash || "#/overview").replace(/^#\/?/, "").split("/");
    var view = parts[0] || "overview";
    document.querySelectorAll("nav a").forEach(function (a) { a.classList.toggle("active", a.id === "nav-" + (view === "household" || view === "proposal" ? "overview" : view)); });
    if (view === "alerts") viewAlerts();
    else if (view === "household") viewHousehold(parts[1]);
    else if (view === "proposal") viewProposal(parts[1]);
    else if (view === "help") viewHelp(parts[1]);
    else if (view === "glossary") viewGlossary();
    else viewOverview();
    window.scrollTo(0, 0);
  }

  var sel = document.getElementById("advisor-select");
  sel.innerHTML = '<option value="ALL">All advisors</option>' + D.advisors.slice().sort(function (a, b) { return a.name.localeCompare(b.name); })
    .map(function (a) { return '<option value="' + a.id + '">' + esc(a.name) + " (" + a.channel + ")</option>"; }).join("");
  if (state.advisor !== "ALL" && !advisorName[state.advisor]) state.advisor = "ALL";
  sel.value = state.advisor;
  sel.addEventListener("change", function () { state.advisor = sel.value; localStorage.setItem("mwp_advisor", sel.value); updateBadge(); route(); });
  document.getElementById("asof").textContent = D.meta.as_of;
  window.addEventListener("hashchange", route);
  updateBadge();
  route();
  startTour(false);
  window.MWP = { state: state, alertsFor: alertsFor, alertList: alertList, startTour: startTour };
})();
