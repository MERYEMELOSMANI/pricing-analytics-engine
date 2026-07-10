/* ── Design tokens ─────────────────────────────────────────────────────────── */
const C = {
  cyan:   '#00d4ff', purple: '#8b5cf6', amber: '#f59e0b',
  green:  '#10b981', red:    '#ef4444', pink:  '#f472b6',
  sky:    '#38bdf8', lime:   '#a3e635',
  text2:  '#94a3b8', text3:  '#475569',
  grid:   'rgba(255,255,255,0.04)',
  border: 'rgba(255,255,255,0.07)',
};

const PALETTE = [C.cyan, C.purple, C.amber, C.green, C.red, C.pink, C.sky, C.lime];

const CHART_DEFAULTS = {
  responsive: true,
  maintainAspectRatio: false,
  animation: { duration: 600, easing: 'easeOutQuart' },
  plugins: {
    legend: { labels: { color: C.text2, font: { family: 'Inter', size: 11 }, boxWidth: 10, padding: 16 } },
    tooltip: {
      backgroundColor: 'rgba(13,21,38,0.95)',
      borderColor: 'rgba(0,212,255,0.2)',
      borderWidth: 1,
      titleColor: '#f1f5f9',
      bodyColor: C.text2,
      padding: 10,
      cornerRadius: 8,
      titleFont: { family: 'Space Grotesk', size: 12, weight: '600' },
      bodyFont:  { family: 'Inter', size: 11 },
    },
  },
  scales: {
    x: {
      grid: { color: C.grid, drawBorder: false },
      ticks: { color: C.text3, font: { family: 'Inter', size: 11 } },
      border: { color: C.border },
    },
    y: {
      grid: { color: C.grid, drawBorder: false },
      ticks: { color: C.text3, font: { family: 'Inter', size: 11 } },
      border: { color: C.border },
    },
  },
};

/* ── State ─────────────────────────────────────────────────────────────────── */
const state = {
  filters: { start: '', end: '', countries: ['United Kingdom'] },
  activeSection: 'overview',
  charts: {},
  cache: {},
  allCountries: [],
};

/* ── API ────────────────────────────────────────────────────────────────────── */
const api = {
  async get(path, params = {}) {
    const qs = new URLSearchParams(params).toString();
    const res = await fetch(`${path}${qs ? '?' + qs : ''}`);
    if (!res.ok) throw new Error(`API error: ${res.status}`);
    return res.json();
  },
  params() {
    return {
      start: state.filters.start,
      end:   state.filters.end,
      countries: state.filters.countries.join(','),
    };
  },
};

/* ── Chart factory ─────────────────────────────────────────────────────────── */
function mkChart(id, type, data, options = {}) {
  const existing = state.charts[id];
  if (existing) existing.destroy();
  const ctx = document.getElementById(id);
  if (!ctx) return null;
  const chart = new Chart(ctx, {
    type,
    data,
    options: Chart.helpers.merge(JSON.parse(JSON.stringify(CHART_DEFAULTS)), options),
  });
  state.charts[id] = chart;
  return chart;
}

/* ── Counter animation ─────────────────────────────────────────────────────── */
function animateValue(el, end, fmt, duration = 1200) {
  const start = performance.now();
  (function step(now) {
    const t = Math.min((now - start) / duration, 1);
    const ease = 1 - Math.pow(1 - t, 4);
    el.textContent = fmt(end * ease);
    if (t < 1) requestAnimationFrame(step);
    else el.textContent = fmt(end);
  })(start);
}

function fmtGBP(n)  { return '£' + Math.round(n).toLocaleString('en-GB'); }
function fmtNum(n)  { return Math.round(n).toLocaleString('en-GB'); }
function fmtGBP2(n) { return '£' + n.toFixed(2); }
function fmtPct(n)  { return n.toFixed(1) + '%'; }

/* ── KPIs ───────────────────────────────────────────────────────────────────── */
async function loadKPIs() {
  const d = await api.get('/api/kpis', api.params());
  animateValue(document.getElementById('kpi-revenue'),   d.revenue,     fmtGBP);
  animateValue(document.getElementById('kpi-orders'),    d.orders,      fmtNum);
  animateValue(document.getElementById('kpi-customers'), d.customers,   fmtNum);
  animateValue(document.getElementById('kpi-aov'),       d.aov,         fmtGBP2);
  animateValue(document.getElementById('kpi-return'),    d.return_rate, fmtPct);
}

/* ── Plain-language insight builder ─────────────────────────────────────────── */
function insight(color, emoji, text) {
  const map = { cyan: '#00d4ff', green: '#10b981', red: '#ef4444', amber: '#f59e0b', purple: '#8b5cf6' };
  const hex = map[color] || map.cyan;
  return `<div class="insight" style="border-color:${hex}20;background:${hex}08">
    <span class="insight-emoji">${emoji}</span>
    <span class="insight-text">${text}</span>
  </div>`;
}

function setInsights(id, html) {
  const el = document.getElementById(id);
  if (el) el.innerHTML = html;
}

/* ── Overview ───────────────────────────────────────────────────────────────── */
async function loadOverview() {
  const [revData, prodData, cntryData] = await Promise.all([
    api.get('/api/revenue',         api.params()),
    api.get('/api/top-products',    api.params()),
    api.get('/api/country-revenue', api.params()),
  ]);

  // Group revenue by country for multi-line chart
  const months    = [...new Set(revData.map(r => r.month))].sort();
  const countries = [...new Set(revData.map(r => r.Country))];
  const datasets  = countries.map((country, i) => {
    const byMonth = Object.fromEntries(
      revData.filter(r => r.Country === country).map(r => [r.month, r.revenue])
    );
    return {
      label: country,
      data: months.map(m => byMonth[m] || null),
      borderColor: PALETTE[i % PALETTE.length],
      backgroundColor: hexA(PALETTE[i % PALETTE.length], 0.06),
      fill: countries.length === 1,
      tension: 0.4,
      pointRadius: 3,
      pointHoverRadius: 6,
      borderWidth: 2,
    };
  });

  mkChart('chart-revenue', 'line',
    { labels: months, datasets },
    { plugins: { legend: { display: countries.length > 1 } } }
  );

  // Top products horizontal bar
  const sorted = [...prodData].sort((a, b) => a.revenue - b.revenue);
  mkChart('chart-top-products', 'bar',
    {
      labels: sorted.map(r => truncate(r.name, 32)),
      datasets: [{
        data: sorted.map(r => r.revenue),
        backgroundColor: sorted.map((_, i) =>
          hexA(PALETTE[i % PALETTE.length], 0.7)
        ),
        borderColor: sorted.map((_, i) => PALETTE[i % PALETTE.length]),
        borderWidth: 1,
        borderRadius: 4,
      }],
    },
    {
      indexAxis: 'y',
      plugins: { legend: { display: false } },
      scales: {
        x: { ...CHART_DEFAULTS.scales.x, ticks: { ...CHART_DEFAULTS.scales.x.ticks, callback: v => '£' + fmtNum(v) } },
        y: { ...CHART_DEFAULTS.scales.y, grid: { display: false } },
      },
    }
  );

  // Country donut
  mkChart('chart-country', 'doughnut',
    {
      labels: cntryData.map(r => r.Country),
      datasets: [{
        data: cntryData.map(r => r.revenue),
        backgroundColor: PALETTE.map(c => hexA(c, 0.75)),
        borderColor: '#080c14',
        borderWidth: 2,
        hoverOffset: 6,
      }],
    },
    {
      cutout: '60%',
      plugins: {
        legend: { position: 'bottom', labels: { ...CHART_DEFAULTS.plugins.legend.labels, boxWidth: 8 } },
      },
      scales: { x: { display: false }, y: { display: false } },
    }
  );

  state.cache['top-products'] = prodData;

  // Overview insights — plain language
  const topProduct = prodData[0];
  const topCountry = cntryData[0];
  const totalRev   = cntryData.reduce((s, r) => s + r.revenue, 0);
  const topCountryPct = totalRev ? Math.round(topCountry?.revenue / totalRev * 100) : 0;

  const lastTwo = revData
    .filter(r => r.Country === (countries[0] || ''))
    .sort((a, b) => a.month > b.month ? 1 : -1)
    .slice(-2);
  const momText = lastTwo.length === 2 && lastTwo[1].mom_pct != null
    ? `Revenue ${lastTwo[1].mom_pct >= 0 ? 'grew' : 'dropped'} <strong>${Math.abs(lastTwo[1].mom_pct)}%</strong> last month.`
    : '';

  setInsights('overview-insights', [
    topProduct ? insight('cyan', '🏆',
      `Your best-selling product is <strong>${escapeHtml(truncate(topProduct.name, 40))}</strong>, bringing in <strong>£${fmtNum(topProduct.revenue)}</strong> in revenue.`)
      : '',
    topCountry ? insight('purple', '🌍',
      `<strong>${escapeHtml(topCountry.Country)}</strong> accounts for <strong>${topCountryPct}%</strong> of all revenue. ${cntryData.length > 1 ? `You sell across ${cntryData.length} countries.` : ''}`)
      : '',
    momText ? insight('green', '📈', momText) : '',
  ].join(''));
}

/* ── Customers ──────────────────────────────────────────────────────────────── */
async function loadCustomers() {
  const [rfm, clv] = await Promise.all([
    api.get('/api/rfm', { end: state.filters.end }),
    api.get('/api/clv'),
  ]);

  const segs = rfm.segments;

  const champion = segs.find(s => s.rfm_label === 'Champion');
  const atRisk   = segs.find(s => s.rfm_label === 'At Risk');
  const lost     = segs.find(s => s.rfm_label === 'Lost');
  const highClv  = clv.summary.find(s => s.clv_tier === 'High Value');

  const atRiskDays = atRisk ? Math.round(atRisk.avg_recency) : 0;
  const atRiskMonths = Math.round(atRiskDays / 30);
  const lostDays = lost ? Math.round(lost.avg_recency) : 0;

  setInsights('rfm-insights', [
    champion ? insight('cyan', '🏆',
      `<strong>${fmtNum(champion.customer_count)} customers</strong> are your best buyers — they shop regularly and spend a lot (avg £${Math.round(champion.avg_monetary)} each). Prioritise keeping them happy.`)
      : '',
    atRisk ? insight('amber', '⚠️',
      `<strong>${fmtNum(atRisk.customer_count)} customers</strong> used to buy regularly but haven't placed an order in about ${atRiskMonths} month${atRiskMonths !== 1 ? 's' : ''}. Send them a discount or reminder before they leave for good.`)
      : '',
    lost ? insight('red', '💀',
      `<strong>${fmtNum(lost.customer_count)} customers</strong> haven't bought anything in over ${Math.round(lostDays / 30)} months. They are likely gone — consider a strong win-back offer or write them off.`)
      : '',
    highClv ? insight('green', '💰',
      `Your top-value customers (${fmtNum(highClv.customer_count)} people) generate <strong>£${fmtNum(highClv.total_revenue)}</strong> combined. That's your most important segment to protect.`)
      : '',
  ].join(''));

  const labels = segs.map(s => s.rfm_label);
  const counts = segs.map(s => s.customer_count);

  mkChart('chart-rfm-bar', 'bar',
    {
      labels,
      datasets: [{
        data: counts,
        backgroundColor: labels.map((_, i) => hexA(PALETTE[i % PALETTE.length], 0.7)),
        borderColor: labels.map((_, i) => PALETTE[i % PALETTE.length]),
        borderWidth: 1,
        borderRadius: 6,
      }],
    },
    {
      plugins: { legend: { display: false } },
      scales: {
        x: { ...CHART_DEFAULTS.scales.x, grid: { display: false } },
        y: CHART_DEFAULTS.scales.y,
      },
    }
  );

  mkChart('chart-rfm-donut', 'doughnut',
    {
      labels,
      datasets: [{
        data: segs.map(s => s.pct_of_customers),
        backgroundColor: labels.map((_, i) => hexA(PALETTE[i % PALETTE.length], 0.8)),
        borderColor: '#080c14',
        borderWidth: 2,
        hoverOffset: 6,
      }],
    },
    {
      cutout: '55%',
      plugins: { legend: { position: 'right', labels: { ...CHART_DEFAULTS.plugins.legend.labels, boxWidth: 8 } } },
      scales: { x: { display: false }, y: { display: false } },
    }
  );

  // CLV
  const tierColors = { 'High Value': C.green, 'Mid Value': C.amber, 'Low Value': C.red };
  const summary = clv.summary;

  mkChart('chart-clv-bar', 'bar',
    {
      labels: summary.map(s => s.clv_tier),
      datasets: [{
        label: 'Total Revenue (£)',
        data: summary.map(s => s.total_revenue),
        backgroundColor: summary.map(s => hexA(tierColors[s.clv_tier] || C.cyan, 0.7)),
        borderColor:     summary.map(s => tierColors[s.clv_tier] || C.cyan),
        borderWidth: 1,
        borderRadius: 6,
      }],
    },
    {
      plugins: { legend: { display: false } },
      scales: {
        x: { ...CHART_DEFAULTS.scales.x, grid: { display: false } },
        y: { ...CHART_DEFAULTS.scales.y, ticks: { ...CHART_DEFAULTS.scales.y.ticks, callback: v => '£' + fmtNum(v) } },
      },
    }
  );

  mkChart('chart-clv-hist', 'bar',
    {
      labels: clv.histogram.labels,
      datasets: [{
        data: clv.histogram.values,
        backgroundColor: hexA(C.purple, 0.6),
        borderColor: C.purple,
        borderWidth: 1,
        borderRadius: 2,
      }],
    },
    {
      plugins: { legend: { display: false } },
      scales: {
        x: { ...CHART_DEFAULTS.scales.x, ticks: { ...CHART_DEFAULTS.scales.x.ticks, maxTicksLimit: 8 } },
        y: CHART_DEFAULTS.scales.y,
      },
    }
  );
}

/* ── Products ────────────────────────────────────────────────────────────────── */
async function loadProducts() {
  const data = await api.get('/api/abc-xyz');
  const sum  = data.summary;
  const prod = data.products;

  const classColors = {
    AX: C.cyan, AY: C.purple, AZ: C.amber,
    BX: C.green, BY: C.sky,  BZ: C.pink,
    CX: C.lime,  CY: C.red,  CZ: '#6b7280',
  };

  // Human-readable names for each class
  const CLASS_NAMES = {
    AX: 'Star Products',          // high revenue, consistent demand
    AY: 'Core Products',          // high revenue, some variability
    AZ: 'Unpredictable Winners',  // high revenue, chaotic demand
    BX: 'Steady Performers',      // medium revenue, consistent demand
    BY: 'Reliable Mid-Range',     // medium revenue, some variability
    BZ: 'Volatile Mid-Range',     // medium revenue, chaotic demand
    CX: 'Low-Value Regulars',     // low revenue, consistent demand
    CY: 'Slow Movers',            // low revenue, some variability
    CZ: 'Problem Products',       // low revenue, chaotic demand
  };

  const classLabel = cls => CLASS_NAMES[cls] ? `${CLASS_NAMES[cls]} (${cls})` : cls;
  const classShort = cls => CLASS_NAMES[cls] || cls;

  mkChart('chart-abc-count', 'bar',
    {
      labels: sum.map(s => classShort(s.abc_xyz)),
      datasets: [{
        data: sum.map(s => s.product_count),
        backgroundColor: sum.map(s => hexA(classColors[s.abc_xyz] || C.cyan, 0.7)),
        borderColor:     sum.map(s => classColors[s.abc_xyz] || C.cyan),
        borderWidth: 1,
        borderRadius: 6,
      }],
    },
    {
      plugins: {
        legend: { display: false },
        tooltip: { ...CHART_DEFAULTS.plugins.tooltip, callbacks: {
          title: items => classLabel(sum[items[0].dataIndex]?.abc_xyz),
          label: ctx => `${ctx.parsed.y} products`,
        }},
      },
      scales: {
        x: { ...CHART_DEFAULTS.scales.x, grid: { display: false }, ticks: { ...CHART_DEFAULTS.scales.x.ticks, maxRotation: 35, font: { size: 10 } } },
        y: CHART_DEFAULTS.scales.y,
      },
    }
  );

  mkChart('chart-abc-rev', 'bar',
    {
      labels: sum.map(s => classShort(s.abc_xyz)),
      datasets: [{
        data: sum.map(s => s.total_revenue),
        backgroundColor: sum.map(s => hexA(classColors[s.abc_xyz] || C.cyan, 0.7)),
        borderColor:     sum.map(s => classColors[s.abc_xyz] || C.cyan),
        borderWidth: 1,
        borderRadius: 6,
      }],
    },
    {
      plugins: {
        legend: { display: false },
        tooltip: { ...CHART_DEFAULTS.plugins.tooltip, callbacks: {
          title: items => classLabel(sum[items[0].dataIndex]?.abc_xyz),
          label: ctx => `£${fmtNum(ctx.parsed.y)} revenue`,
        }},
      },
      scales: {
        x: { ...CHART_DEFAULTS.scales.x, grid: { display: false }, ticks: { ...CHART_DEFAULTS.scales.x.ticks, maxRotation: 35, font: { size: 10 } } },
        y: { ...CHART_DEFAULTS.scales.y, ticks: { ...CHART_DEFAULTS.scales.y.ticks, callback: v => '£' + fmtNum(v) } },
      },
    }
  );

  // Scatter: revenue vs demand variability
  const scatterData = prod
    .filter(p => p.cv != null && p.total_revenue != null)
    .map(p => ({
      x: p.total_revenue,
      y: p.cv,
      label: p.Description_clean,
      cls: p.abc_xyz,
    }));

  const classes = [...new Set(scatterData.map(p => p.cls))];
  const scatterDatasets = classes.map((cls, i) => ({
    label: classLabel(cls),
    data: scatterData.filter(p => p.cls === cls).map(p => ({ x: p.x, y: p.y, label: p.label })),
    backgroundColor: hexA(classColors[cls] || PALETTE[i], 0.7),
    borderColor: classColors[cls] || PALETTE[i],
    borderWidth: 1,
    pointRadius: 5,
    pointHoverRadius: 8,
  }));

  mkChart('chart-abc-scatter', 'scatter', { datasets: scatterDatasets }, {
    plugins: {
      tooltip: {
        ...CHART_DEFAULTS.plugins.tooltip,
        callbacks: {
          label: ctx => `${ctx.raw.label}  |  Rev: £${fmtNum(ctx.raw.x)}  |  Demand variability: ${ctx.raw.y?.toFixed(2)}`,
        },
      },
    },
    scales: {
      x: { ...CHART_DEFAULTS.scales.x, type: 'logarithmic', ticks: { ...CHART_DEFAULTS.scales.x.ticks, callback: v => '£' + fmtNum(v) } },
      y: { ...CHART_DEFAULTS.scales.y, title: { display: true, text: 'Demand variability (higher = more unpredictable)', color: C.text3, font: { size: 11 } } },
    },
  });

  state.cache['abc-xyz'] = prod;

  // Product name table
  const classColorsPill = {
    AX: 'pill-cyan', AY: 'pill-purple', AZ: 'pill-amber',
    BX: 'pill-green', BY: 'pill-sky', BZ: 'pill-pink',
    CX: 'pill-lime',  CY: 'pill-red',  CZ: '',
  };

  const demandLabel = cv => {
    if (cv == null) return '—';
    if (cv < 0.5)  return '<span style="color:#10b981">Predictable</span>';
    if (cv < 1.0)  return '<span style="color:#f59e0b">Variable</span>';
    return '<span style="color:#ef4444">Unpredictable</span>';
  };

  function renderProductTable(filter = '', search = '') {
    const filtered = prod.filter(p =>
      (!filter || p.abc_xyz === filter) &&
      (!search || (p.Description_clean || '').toLowerCase().includes(search.toLowerCase()))
    );
    const shown = filtered.slice(0, 200);
    document.getElementById('product-list-body').innerHTML = shown.map(p => `
      <tr>
        <td style="font-weight:500;color:var(--text-1)">${escapeHtml(p.Description_clean) || '—'}</td>
        <td><span class="pill ${classColorsPill[p.abc_xyz] || ''}" style="${!classColorsPill[p.abc_xyz] ? 'background:rgba(107,114,128,0.15);color:#9ca3af' : ''}">${CLASS_NAMES[p.abc_xyz] || p.abc_xyz}</span></td>
        <td>£${fmtNum(p.total_revenue || 0)}</td>
        <td>${Math.round(p.avg_qty || 0).toLocaleString('en-GB')} units/month</td>
        <td>${demandLabel(p.cv)}</td>
      </tr>
    `).join('');
    document.getElementById('product-list-count').textContent =
      `Showing ${shown.length} of ${filtered.length} products${filter ? ` in "${CLASS_NAMES[filter]}"` : ''}${search ? ` matching "${search}"` : ''}`;
  }

  renderProductTable();

  // Category tab filter
  let activeClass = '';
  let searchTerm  = '';
  document.getElementById('product-filter-tabs').querySelectorAll('.ptab').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.ptab').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      activeClass = btn.dataset.cls;
      renderProductTable(activeClass, searchTerm);
    });
  });

  document.getElementById('product-search').addEventListener('input', e => {
    searchTerm = e.target.value;
    renderProductTable(activeClass, searchTerm);
  });

  // Products insights — plain language
  const axClass = sum.find(s => s.abc_xyz === 'AX');
  const ayClass = sum.find(s => s.abc_xyz === 'AY');
  const azClass = sum.find(s => s.abc_xyz === 'AZ');
  const cGroup  = sum.filter(s => s.abc_xyz?.startsWith('C'));
  const cCount  = cGroup.reduce((t, s) => t + (s.product_count || 0), 0);
  const topARevTotal = sum.filter(s => s.abc_xyz?.startsWith('A')).reduce((t, s) => t + (s.total_revenue || 0), 0);
  const totalRevAll  = sum.reduce((t, s) => t + (s.total_revenue || 0), 0);
  const aRevPct = totalRevAll ? Math.round(topARevTotal / totalRevAll * 100) : 0;

  setInsights('products-insights', [
    insight('cyan', '💎',
      `Your top products (those starting with A) make up only a fraction of your catalogue but generate <strong>${aRevPct}% of all your revenue</strong>. These are your most critical products — never let them run out of stock and be very careful before changing their prices.`),
    axClass ? insight('green', '✅',
      `<strong>${fmtNum(axClass.product_count)} products</strong> are both top-revenue and sell consistently every month. These are your safest products to stock heavily.`)
      : '',
    azClass ? insight('amber', '⚠️',
      `<strong>${fmtNum(azClass.product_count)} products</strong> bring in a lot of revenue but their sales are unpredictable — sometimes very high, sometimes not. Be careful with pricing changes on these.`)
      : '',
    cCount ? insight('red', '🗑️',
      `<strong>${fmtNum(cCount)} products</strong> contribute very little revenue. Consider reducing stock, discontinuing, or bundling them with better-selling items.`)
      : '',
  ].join(''));
}

/* ── Elasticity ──────────────────────────────────────────────────────────────── */
async function loadElasticity() {
  const data = await api.get('/api/elasticity', api.params());
  const el   = data.elasticity;

  const catColors = {
    'High Elasticity':     C.red,
    'Moderate Elasticity': C.amber,
    'Inelastic / Premium': C.green,
  };
  const cats = [...new Set(el.map(e => e.elasticity_label).filter(Boolean))];

  const datasets = cats.map(cat => ({
    label: cat,
    data: el
      .filter(e => e.elasticity_label === cat)
      .map(e => ({ x: e.avg_price, y: e.elasticity_score, r: Math.max(4, Math.min(20, (e.avg_monthly_qty || 10) / 15)), label: e.Description_clean })),
    backgroundColor: hexA(catColors[cat] || C.cyan, 0.6),
    borderColor: catColors[cat] || C.cyan,
    borderWidth: 1,
  }));

  mkChart('chart-elasticity', 'bubble', { datasets }, {
    plugins: {
      tooltip: {
        ...CHART_DEFAULTS.plugins.tooltip,
        callbacks: {
          label: ctx => `${ctx.raw.label}  |  Price: £${ctx.raw.x?.toFixed(2)}  Elasticity: ${ctx.raw.y?.toFixed(3)}`,
        },
      },
    },
    scales: {
      x: { ...CHART_DEFAULTS.scales.x, title: { display: true, text: 'Avg Price (£)', color: C.text3, font: { size: 11 } } },
      y: {
        ...CHART_DEFAULTS.scales.y,
        title: { display: true, text: 'Elasticity Score', color: C.text3, font: { size: 11 } },
      },
    },
  });

  // Table
  const tbody = document.getElementById('elasticity-table');
  tbody.innerHTML = el.slice(0, 60).map(e => `
    <tr>
      <td>${escapeHtml(truncate(e.Description_clean, 36))}</td>
      <td style="color:${e.elasticity_score < 0 ? C.red : C.green}">${e.elasticity_score?.toFixed(3) ?? '—'}</td>
      <td>£${e.avg_price?.toFixed(2) ?? '—'}</td>
      <td>${Math.round(e.avg_monthly_qty ?? 0)}</td>
      <td><span class="pill ${e.confidence === 'High' ? 'pill-cyan' : e.confidence === 'Medium' ? 'pill-purple' : 'pill-amber'}">${e.confidence}</span></td>
      <td>${e.elasticity_label}</td>
    </tr>
  `).join('');

  state.cache['elasticity'] = el;

  // Elasticity insights — plain language
  const sensitive    = el.filter(e => e.elasticity_label === 'High Elasticity').length;
  const inelastic    = el.filter(e => e.elasticity_label === 'Inelastic / Premium').length;
  const moderate     = el.filter(e => e.elasticity_label === 'Moderate Elasticity').length;
  const highConf     = el.filter(e => e.confidence === 'High').length;

  setInsights('elasticity-insights', [
    sensitive ? insight('red', '📉',
      `<strong>${fmtNum(sensitive)} products</strong> are very sensitive to price changes — when you raise their price, customers clearly buy less. Avoid price increases on these unless necessary.`)
      : '',
    inelastic ? insight('green', '💪',
      `<strong>${fmtNum(inelastic)} products</strong> are not sensitive to price — customers buy them regardless of price. You may have room to increase prices here without losing sales.`)
      : '',
    moderate ? insight('amber', '⚖️',
      `<strong>${fmtNum(moderate)} products</strong> show moderate sensitivity. Test small price changes (5%) and monitor sales before making bigger moves.`)
      : '',
    insight('purple', '📊',
      `Analysis is based on <strong>${fmtNum(el.length)} products</strong> with enough sales history. ${highConf} have high-confidence data.`),
  ].join(''));
}

/* ── Recommendations ─────────────────────────────────────────────────────────── */
async function loadRecommendations() {
  const data = await api.get('/api/elasticity', api.params());
  const rec  = data.recommendations;

  // Top impact bar chart
  const top = [...rec].sort((a, b) => Math.abs(b.revenue_impact_10pct) - Math.abs(a.revenue_impact_10pct)).slice(0, 15);
  const sorted = [...top].sort((a, b) => a.revenue_impact_10pct - b.revenue_impact_10pct);

  mkChart('chart-rec-impact', 'bar',
    {
      labels: sorted.map(r => truncate(r.Description_clean, 28)),
      datasets: [{
        data: sorted.map(r => r.revenue_impact_10pct),
        backgroundColor: sorted.map(r => hexA(r.revenue_impact_10pct >= 0 ? C.green : C.red, 0.7)),
        borderColor:     sorted.map(r => r.revenue_impact_10pct >= 0 ? C.green : C.red),
        borderWidth: 1,
        borderRadius: 4,
      }],
    },
    {
      indexAxis: 'y',
      plugins: { legend: { display: false } },
      scales: {
        x: { ...CHART_DEFAULTS.scales.x, ticks: { ...CHART_DEFAULTS.scales.x.ticks, callback: v => '£' + fmtNum(v) } },
        y: { ...CHART_DEFAULTS.scales.y, grid: { display: false } },
      },
    }
  );

  // Actions donut
  const actionCounts = {};
  rec.forEach(r => { actionCounts[r.suggested_action] = (actionCounts[r.suggested_action] || 0) + 1; });
  const actions = Object.entries(actionCounts);

  mkChart('chart-rec-donut', 'doughnut',
    {
      labels: actions.map(([a]) => a),
      datasets: [{
        data: actions.map(([, c]) => c),
        backgroundColor: PALETTE.map(c => hexA(c, 0.75)),
        borderColor: '#080c14',
        borderWidth: 2,
      }],
    },
    {
      cutout: '55%',
      plugins: { legend: { position: 'bottom', labels: { ...CHART_DEFAULTS.plugins.legend.labels, boxWidth: 8 } } },
      scales: { x: { display: false }, y: { display: false } },
    }
  );

  // Table
  const actionColors = {
    'Consider 10% price reduction': C.red,
    'Room to increase price':       C.green,
    'Monitor — moderate sensitivity': C.amber,
    'No action needed':             C.text3,
  };

  document.getElementById('rec-table').innerHTML = rec.slice(0, 60).map(r => `
    <tr>
      <td>${escapeHtml(truncate(r.Description_clean, 36))}</td>
      <td style="color:${r.elasticity_score < 0 ? C.red : C.green}">${r.elasticity_score?.toFixed(3) ?? '—'}</td>
      <td>£${r.avg_price?.toFixed(2) ?? '—'}</td>
      <td style="color:${actionColors[r.suggested_action] || C.text2};font-size:11px">${r.suggested_action}</td>
      <td style="color:${r.revenue_impact_10pct >= 0 ? C.green : C.red};font-weight:600">
        £${r.revenue_impact_10pct != null ? Math.round(Math.abs(r.revenue_impact_10pct)).toLocaleString('en-GB') : '—'}
        ${r.revenue_impact_10pct != null ? (r.revenue_impact_10pct >= 0 ? '▲' : '▼') : ''}
      </td>
    </tr>
  `).join('');

  state.cache['recommendations'] = rec;

  // Recommendation insights — plain language
  const canRaise   = rec.filter(r => r.suggested_action === 'Room to increase price');
  const shouldCut  = rec.filter(r => r.suggested_action === 'Consider 10% price reduction');
  const gainRaise  = canRaise.reduce((t, r) => t + Math.abs(r.revenue_impact_10pct || 0), 0);
  const gainCut    = shouldCut.reduce((t, r) => t + Math.abs(r.revenue_impact_10pct || 0), 0);

  setInsights('rec-insights', [
    canRaise.length ? insight('green', '💰',
      `<strong>${fmtNum(canRaise.length)} products</strong> could earn more if you raised the price — customers aren't price-sensitive on these. Potential gain: <strong>+£${fmtNum(gainRaise)}</strong>.`)
      : '',
    shouldCut.length ? insight('cyan', '🎯',
      `<strong>${fmtNum(shouldCut.length)} products</strong> could sell significantly more if you lowered the price. The increased volume would more than compensate — estimated gain: <strong>+£${fmtNum(gainCut)}</strong>.`)
      : '',
    insight('amber', '⚡',
      `Total estimated revenue opportunity from price optimisation: <strong>£${fmtNum(gainRaise + gainCut)}</strong>. These are estimates — always test price changes gradually.`),
  ].join(''));
}

/* ── Forecast ────────────────────────────────────────────────────────────────── */
async function loadForecast() {
  const country = state.filters.countries[0] || 'United Kingdom';
  const data    = await api.get('/api/forecast', { country });

  const hist = data.history;
  const fore = data.forecast;

  const allDates    = [...hist.map(r => r.date), ...fore.map(r => r.date)];
  const histRevenue = hist.map(r => ({ x: r.date, y: r.revenue }));
  const foreCast    = fore.map(r => ({ x: r.date, y: r.forecast }));
  const foreUpper   = fore.map(r => ({ x: r.date, y: r.upper_bound }));
  const foreLower   = fore.map(r => ({ x: r.date, y: r.lower_bound }));

  mkChart('chart-forecast', 'line',
    {
      datasets: [
        {
          label: 'Historical',
          data: histRevenue,
          borderColor: C.cyan,
          backgroundColor: hexA(C.cyan, 0.06),
          fill: true,
          tension: 0.4,
          pointRadius: 3,
          pointHoverRadius: 6,
          borderWidth: 2.5,
        },
        {
          label: 'Forecast',
          data: foreCast,
          borderColor: C.amber,
          backgroundColor: 'transparent',
          borderDash: [6, 3],
          tension: 0.4,
          pointRadius: 4,
          pointHoverRadius: 7,
          borderWidth: 2.5,
        },
        {
          label: 'Upper bound',
          data: foreUpper,
          borderColor: 'transparent',
          backgroundColor: hexA(C.amber, 0.08),
          fill: '+1',
          tension: 0.4,
          pointRadius: 0,
          borderWidth: 0,
        },
        {
          label: 'Lower bound',
          data: foreLower,
          borderColor: 'transparent',
          backgroundColor: 'transparent',
          fill: false,
          tension: 0.4,
          pointRadius: 0,
          borderWidth: 0,
        },
      ],
    },
    {
      parsing: { xAxisKey: 'x', yAxisKey: 'y' },
      plugins: { legend: { labels: { filter: item => !['Upper bound', 'Lower bound'].includes(item.text) } } },
      scales: {
        x: { ...CHART_DEFAULTS.scales.x, ticks: { ...CHART_DEFAULTS.scales.x.ticks, maxTicksLimit: 12, maxRotation: 45 } },
        y: { ...CHART_DEFAULTS.scales.y, ticks: { ...CHART_DEFAULTS.scales.y.ticks, callback: v => '£' + fmtNum(v) } },
      },
    }
  );

  // Forecast insights — plain language
  const lastHistDate = hist[hist.length - 1]?.date;
  const future = fore.filter(r => r.date > lastHistDate);
  // Build insights after we have `future`
  if (future.length) {
    const next       = future[0];
    const lastActual = hist[hist.length - 1];
    const change     = lastActual ? Math.round((next.forecast - lastActual.revenue) / lastActual.revenue * 100) : null;
    const allFore    = future.map(r => r.forecast);
    const peakMonth  = future[allFore.indexOf(Math.max(...allFore))]?.date;
    const country    = state.filters.countries[0] || 'United Kingdom';

    setInsights('forecast-insights', [
      insight('cyan', '🔮',
        `Based on past sales patterns, <strong>${escapeHtml(country)}</strong> is expected to generate <strong>£${fmtNum(next.forecast)}</strong> next month${change !== null ? ` — that's ${change >= 0 ? '<strong style="color:#10b981">+' : '<strong style="color:#ef4444">'}${change}%</strong> vs this month` : ''}.`),
      peakMonth ? insight('amber', '📅',
        `The strongest forecast month in the next 3 months is <strong>${peakMonth}</strong>. Plan your stock and promotions around this period.`)
        : '',
      insight('purple', '📏',
        `The shaded band on the chart shows the uncertainty range. The actual result will most likely land somewhere between the lower and upper bounds.`),
    ].join(''));
  }

  document.getElementById('forecast-table').innerHTML = future.map(r => `
    <tr>
      <td>${r.date}</td>
      <td style="font-weight:600;color:var(--text-1)">£${fmtNum(r.forecast)}</td>
      <td style="color:var(--text-3)">£${fmtNum(r.lower_bound)}</td>
      <td style="color:var(--text-3)">£${fmtNum(r.upper_bound)}</td>
    </tr>
  `).join('');
}

/* ── Navigation ──────────────────────────────────────────────────────────────── */
const SECTION_META = {
  overview:        { title: 'Overview',         sub: 'Revenue performance and key metrics' },
  customers:       { title: 'Customers',         sub: 'RFM segmentation and lifetime value' },
  products:        { title: 'Products',          sub: 'ABC-XYZ product classification' },
  elasticity:      { title: 'Price Elasticity',  sub: 'How demand responds to price changes' },
  recommendations: { title: 'Recommendations',   sub: 'Actionable pricing suggestions' },
  forecast:        { title: 'Forecast',           sub: 'Revenue projection — next 3 months' },
};

const SECTION_LOADERS = {
  overview:        loadOverview,
  customers:       loadCustomers,
  products:        loadProducts,
  elasticity:      loadElasticity,
  recommendations: loadRecommendations,
  forecast:        loadForecast,
};

function navigate(section) {
  document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
  document.querySelector(`[data-section="${section}"]`)?.classList.add('active');

  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  document.getElementById(`section-${section}`)?.classList.add('active');

  const meta = SECTION_META[section] || {};
  document.getElementById('topbar-title').textContent = meta.title || section;
  document.getElementById('topbar-sub').textContent   = meta.sub   || '';

  state.activeSection = section;
  const loader = SECTION_LOADERS[section];
  if (loader) loader().catch(err => console.error(`Failed to load "${section}" section:`, err));
}

/* ── Multi-select dropdown ───────────────────────────────────────────────────── */
function buildCountryDropdown(countries) {
  state.allCountries = countries;
  const list = document.getElementById('country-list');

  function renderList(filter = '') {
    const filtered = countries.filter(c => c.toLowerCase().includes(filter.toLowerCase()));
    list.innerHTML = filtered.map(c => `
      <label class="dropdown-item">
        <input type="checkbox" value="${escapeHtml(c)}" ${state.filters.countries.includes(c) ? 'checked' : ''}>
        ${escapeHtml(c)}
      </label>
    `).join('');
    list.querySelectorAll('input[type=checkbox]').forEach(cb => {
      cb.addEventListener('change', () => {
        if (cb.checked) {
          if (!state.filters.countries.includes(cb.value)) state.filters.countries.push(cb.value);
        } else {
          state.filters.countries = state.filters.countries.filter(c => c !== cb.value);
        }
        updateCountryLabel();
      });
    });
  }

  renderList();

  document.getElementById('country-search').addEventListener('input', e => renderList(e.target.value));
  document.getElementById('select-all-btn').addEventListener('click', () => {
    state.filters.countries = [...countries];
    renderList(document.getElementById('country-search').value);
    updateCountryLabel();
  });
  document.getElementById('clear-btn').addEventListener('click', () => {
    state.filters.countries = [];
    renderList(document.getElementById('country-search').value);
    updateCountryLabel();
  });
}

function updateCountryLabel() {
  const n = state.filters.countries.length;
  document.getElementById('country-label').textContent =
    n === 0 ? 'No countries' :
    n === 1 ? state.filters.countries[0] :
    `${n} countries`;
}

/* ── Utils ────────────────────────────────────────────────────────────────────── */
function hexA(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r},${g},${b},${alpha})`;
}

function truncate(str, n) {
  if (!str) return '';
  return str.length > n ? str.slice(0, n) + '…' : str;
}

function escapeHtml(str) {
  if (str == null) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function downloadCSV(key) {
  const data = state.cache[key];
  if (!data || !data.length) return;
  const headers = Object.keys(data[0]).join(',');
  const rows    = data.map(r => Object.values(r).map(v => `"${v ?? ''}"`).join(',')).join('\n');
  const blob    = new Blob([headers + '\n' + rows], { type: 'text/csv' });
  const url     = URL.createObjectURL(blob);
  const a       = document.createElement('a');
  a.href = url; a.download = `${key}.csv`; a.click();
  URL.revokeObjectURL(url);
}

/* ── Init ─────────────────────────────────────────────────────────────────────── */
async function init() {
  const filters = await api.get('/api/filters');

  // Set dates
  document.getElementById('start-date').value = filters.min_date;
  document.getElementById('end-date').value   = filters.max_date;
  state.filters.start = filters.min_date;
  state.filters.end   = filters.max_date;

  // Build dropdown
  buildCountryDropdown(filters.countries);
  updateCountryLabel();

  // Dropdown toggle
  const trigger  = document.getElementById('country-trigger');
  const dropdown = document.getElementById('country-dropdown');
  trigger.addEventListener('click', e => {
    e.stopPropagation();
    const open = dropdown.classList.toggle('open');
    trigger.classList.toggle('open', open);
  });
  document.addEventListener('click', e => {
    if (!e.target.closest('.multi-select-wrapper')) {
      dropdown.classList.remove('open');
      trigger.classList.remove('open');
    }
  });

  // Nav clicks
  document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', () => navigate(item.dataset.section));
  });

  // Apply btn
  document.getElementById('apply-btn').addEventListener('click', () => {
    state.filters.start = document.getElementById('start-date').value;
    state.filters.end   = document.getElementById('end-date').value;
    if (!state.filters.countries.length) state.filters.countries = ['United Kingdom'];
    updateCountryLabel();
    // Destroy all charts so they rebuild fresh
    Object.values(state.charts).forEach(c => c.destroy());
    state.charts = {};
    loadKPIs().catch(err => console.error('Failed to load KPIs:', err));
    const loader = SECTION_LOADERS[state.activeSection];
    if (loader) loader().catch(err => console.error(`Failed to load "${state.activeSection}" section:`, err));
  });

  // Load initial data
  await loadKPIs();
  navigate('overview');
}

document.addEventListener('DOMContentLoaded', () => {
  init().catch(err => {
    console.error('Dashboard failed to initialise:', err);
    document.getElementById('app').innerHTML =
      '<div style="padding:40px;color:#94a3b8;font-family:sans-serif">' +
      'Could not load the dashboard. Is the API running and has <code>load_data.py</code> been run? ' +
      'Check the browser console for details.</div>';
  });
});
