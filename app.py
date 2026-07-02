import streamlit as st
import streamlit.components.v1 as components
import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from config import DB_PATH
from analytics.rfm import compute_rfm, segment_summary
from analytics.clv import compute_clv, clv_summary
from analytics.abc_xyz import compute_abc_xyz, abc_xyz_summary
from analytics.elasticity import compute_elasticity, compute_price_recommendations
from analytics.forecast import compute_forecast

st.set_page_config(
    page_title="Pricing Engine",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Premium CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');

*, *::before, *::after { box-sizing: border-box; }

.stApp {
    background: #070c18 !important;
    font-family: 'Inter', sans-serif !important;
    color: #e2e8f0 !important;
}

#MainMenu, footer { visibility: hidden; }
.stDeployButton { display: none !important; }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #080e1f 0%, #0b1530 100%) !important;
    border-right: 1px solid rgba(0,212,255,0.08) !important;
}
[data-testid="stSidebar"]::before {
    content: '';
    display: block;
    height: 3px;
    background: linear-gradient(90deg, #00d4ff, #7c3aed, #f59e0b);
}
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span { color: #64748b !important; font-size: 11px !important; font-weight: 600 !important; text-transform: uppercase !important; letter-spacing: 0.08em !important; }
[data-testid="stSidebar"] .stMarkdown h1,
[data-testid="stSidebar"] .stMarkdown h2 { color: #e2e8f0 !important; text-transform: none !important; letter-spacing: 0 !important; font-size: 1rem !important; }

/* ── Typography ── */
h1 {
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 2.2rem !important;
    font-weight: 700 !important;
    background: linear-gradient(135deg, #00d4ff 0%, #a78bfa 50%, #f59e0b 100%) !important;
    -webkit-background-clip: text !important;
    -webkit-text-fill-color: transparent !important;
    background-clip: text !important;
    letter-spacing: -0.02em !important;
    line-height: 1.2 !important;
}
h2 { font-family: 'Space Grotesk', sans-serif !important; font-size: 1.2rem !important; font-weight: 600 !important; color: #cbd5e1 !important; letter-spacing: -0.01em !important; }
h3 { color: #94a3b8 !important; font-size: 0.95rem !important; font-weight: 500 !important; }
p  { color: #94a3b8 !important; }

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] {
    background: rgba(255,255,255,0.025) !important;
    border-radius: 14px !important;
    padding: 5px !important;
    border: 1px solid rgba(255,255,255,0.06) !important;
    gap: 3px !important;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    border-radius: 10px !important;
    color: #475569 !important;
    font-weight: 500 !important;
    font-size: 13px !important;
    padding: 8px 18px !important;
    border: none !important;
    transition: all 0.25s ease !important;
}
.stTabs [data-baseweb="tab"]:hover { color: #cbd5e1 !important; background: rgba(255,255,255,0.04) !important; }
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, rgba(0,212,255,0.12), rgba(124,58,237,0.12)) !important;
    color: #00d4ff !important;
    border: 1px solid rgba(0,212,255,0.2) !important;
    font-weight: 600 !important;
}
.stTabs [data-baseweb="tab-highlight"] { display: none !important; }

/* ── Metric cards ── */
[data-testid="metric-container"] {
    background: rgba(255,255,255,0.025) !important;
    border: 1px solid rgba(255,255,255,0.07) !important;
    border-radius: 16px !important;
    padding: 20px 22px !important;
    backdrop-filter: blur(20px) !important;
    transition: all 0.3s ease !important;
    position: relative !important;
    overflow: hidden !important;
}
[data-testid="metric-container"]:hover {
    transform: translateY(-3px) !important;
    border-color: rgba(0,212,255,0.25) !important;
    box-shadow: 0 12px 40px rgba(0,212,255,0.08) !important;
}
[data-testid="stMetricValue"] {
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 1.75rem !important;
    font-weight: 700 !important;
    color: #f1f5f9 !important;
}
[data-testid="stMetricLabel"] {
    color: #475569 !important;
    font-size: 10px !important;
    font-weight: 700 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.12em !important;
}
[data-testid="stMetricDelta"] { font-size: 12px !important; }

/* ── Divider ── */
hr { border: none !important; height: 1px !important; background: linear-gradient(90deg, transparent, rgba(0,212,255,0.2), rgba(124,58,237,0.2), transparent) !important; margin: 28px 0 !important; }

/* ── Buttons ── */
.stDownloadButton button {
    background: linear-gradient(135deg, rgba(0,212,255,0.08), rgba(124,58,237,0.08)) !important;
    border: 1px solid rgba(0,212,255,0.25) !important;
    color: #00d4ff !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
    font-size: 12px !important;
    transition: all 0.2s ease !important;
    letter-spacing: 0.02em !important;
}
.stDownloadButton button:hover {
    background: linear-gradient(135deg, rgba(0,212,255,0.15), rgba(124,58,237,0.15)) !important;
    box-shadow: 0 4px 20px rgba(0,212,255,0.15) !important;
    transform: translateY(-1px) !important;
}

/* ── Inputs ── */
[data-testid="stMultiSelect"] > div > div,
[data-testid="stSelectbox"] > div > div {
    background: rgba(255,255,255,0.04) !important;
    border: 1px solid rgba(255,255,255,0.09) !important;
    border-radius: 10px !important;
    color: #e2e8f0 !important;
    transition: border-color 0.2s !important;
}
[data-testid="stMultiSelect"] > div > div:focus-within,
[data-testid="stSelectbox"] > div > div:focus-within { border-color: rgba(0,212,255,0.4) !important; }

/* ── Charts ── */
[data-testid="stPlotlyChart"] {
    border: 1px solid rgba(255,255,255,0.05) !important;
    border-radius: 16px !important;
    overflow: hidden !important;
    background: rgba(255,255,255,0.015) !important;
    padding: 4px !important;
}

/* ── Dataframe ── */
[data-testid="stDataFrame"] {
    border: 1px solid rgba(255,255,255,0.06) !important;
    border-radius: 14px !important;
    overflow: hidden !important;
}

/* ── Expander ── */
[data-testid="stExpander"] {
    background: rgba(255,255,255,0.02) !important;
    border: 1px solid rgba(255,255,255,0.06) !important;
    border-radius: 12px !important;
}

/* ── Spinner ── */
.stSpinner > div { border-top-color: #00d4ff !important; }

/* ── Caption ── */
[data-testid="stCaptionContainer"] p { color: #334155 !important; font-size: 11px !important; }

/* ── Markdown table ── */
table { width: 100%; border-collapse: collapse; font-size: 13px; }
th { background: rgba(0,212,255,0.06) !important; color: #64748b !important; font-size: 11px !important; text-transform: uppercase; letter-spacing: 0.08em; padding: 10px 14px !important; border-bottom: 1px solid rgba(255,255,255,0.07) !important; font-weight: 600 !important; }
td { padding: 9px 14px !important; border-bottom: 1px solid rgba(255,255,255,0.04) !important; color: #cbd5e1 !important; }
tr:hover td { background: rgba(255,255,255,0.025) !important; }

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.08); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: rgba(0,212,255,0.25); }

/* ── Custom components ── */
.section-header {
    display: flex;
    align-items: center;
    gap: 10px;
    margin: 8px 0 20px 0;
}
.badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
}
.badge-blue   { background: rgba(0,212,255,0.1);   color: #00d4ff; border: 1px solid rgba(0,212,255,0.2); }
.badge-purple { background: rgba(124,58,237,0.1);  color: #a78bfa; border: 1px solid rgba(124,58,237,0.2); }
.badge-green  { background: rgba(16,185,129,0.1);  color: #34d399; border: 1px solid rgba(16,185,129,0.2); }
.badge-amber  { background: rgba(245,158,11,0.1);  color: #fbbf24; border: 1px solid rgba(245,158,11,0.2); }

.insight-row {
    display: flex;
    gap: 12px;
    margin: 16px 0;
    flex-wrap: wrap;
}
.insight-card {
    flex: 1;
    min-width: 200px;
    background: linear-gradient(135deg, rgba(0,212,255,0.04), rgba(124,58,237,0.04));
    border: 1px solid rgba(0,212,255,0.12);
    border-left: 3px solid #00d4ff;
    border-radius: 0 12px 12px 0;
    padding: 12px 16px;
    font-size: 13px;
    color: #94a3b8;
    line-height: 1.5;
}
.insight-card strong { color: #e2e8f0; }
</style>
""", unsafe_allow_html=True)

# ── Plotly base layout ────────────────────────────────────────────────────────
def themed(fig, title=""):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", color="#64748b", size=12),
        title=dict(text=title, font=dict(family="Space Grotesk", size=15, color="#cbd5e1"), x=0.01),
        xaxis=dict(gridcolor="rgba(255,255,255,0.04)", linecolor="rgba(255,255,255,0.08)", tickfont=dict(size=11)),
        yaxis=dict(gridcolor="rgba(255,255,255,0.04)", linecolor="rgba(255,255,255,0.08)", tickfont=dict(size=11)),
        margin=dict(l=16, r=16, t=48, b=16),
        legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor="rgba(255,255,255,0.06)", borderwidth=1, font=dict(size=11)),
        hoverlabel=dict(bgcolor="#0d1f3c", bordercolor="rgba(0,212,255,0.3)", font=dict(family="Inter", size=12)),
    )
    return fig

CYAN    = "#00d4ff"
PURPLE  = "#7c3aed"
AMBER   = "#f59e0b"
GREEN   = "#10b981"
RED     = "#ef4444"
PALETTE = [CYAN, PURPLE, AMBER, GREEN, RED, "#f472b6", "#38bdf8", "#a3e635"]

# ── Connection ────────────────────────────────────────────────────────────────
@st.cache_resource
def get_con():
    if not DB_PATH.exists():
        st.error("Database not found. Run `python load_data.py` first.")
        st.stop()
    return duckdb.connect(str(DB_PATH), read_only=True)

@st.cache_data(ttl=600)
def q(sql):
    return get_con().execute(sql).df()

con = get_con()

# ── Sidebar ───────────────────────────────────────────────────────────────────
st.sidebar.markdown("## 📊 Pricing Engine")
st.sidebar.markdown("---")

bounds  = q("SELECT MIN(InvoiceDate)::DATE AS lo, MAX(InvoiceDate)::DATE AS hi FROM transactions WHERE IsReturn=0")
min_d, max_d = bounds["lo"][0], bounds["hi"][0]

date_range = st.sidebar.date_input("Date Range", value=(min_d, max_d), min_value=min_d, max_value=max_d)
start_d, end_d = (date_range[0], date_range[1]) if len(date_range) == 2 else (min_d, max_d)

all_countries = q("SELECT DISTINCT Country FROM transactions WHERE IsReturn=0 ORDER BY Country")["Country"].tolist()
selected = st.sidebar.multiselect("Countries", all_countries, default=["United Kingdom"])
if not selected:
    selected = all_countries

country_list = "', '".join(selected)
date_f = f"InvoiceDate >= '{start_d}' AND InvoiceDate <= '{end_d}'"
base_f = f"IsReturn=0 AND Price>0 AND Quantity>0 AND {date_f} AND Country IN ('{country_list}')"

st.sidebar.markdown("---")
st.sidebar.markdown(f"**{len(selected)}** countr{'y' if len(selected)==1 else 'ies'} selected")
st.sidebar.caption(f"{min_d} → {max_d}")

# ── Header ────────────────────────────────────────────────────────────────────
col_h1, col_h2 = st.columns([3, 1])
with col_h1:
    st.title("Dynamic Pricing Analytics Engine")
    st.caption(f"Online Retail II  ·  {start_d} → {end_d}  ·  {len(selected)} countr{'y' if len(selected)==1 else 'ies'}")

# ── Animated KPI cards ────────────────────────────────────────────────────────
kpis = q(f"""
    SELECT
        ROUND(SUM(CASE WHEN IsReturn=0 THEN LineRevenue ELSE 0 END), 0)             AS revenue,
        COUNT(DISTINCT CASE WHEN IsReturn=0 THEN Invoice END)                       AS orders,
        COUNT(DISTINCT CASE WHEN IsReturn=0 THEN "Customer ID" END)                 AS customers,
        ROUND(SUM(CASE WHEN IsReturn=0 THEN LineRevenue ELSE 0 END)
            / NULLIF(COUNT(DISTINCT CASE WHEN IsReturn=0 THEN Invoice END),0), 2)   AS aov,
        ROUND(100.0 * SUM(IsReturn) / COUNT(*), 2)                                  AS return_rate
    FROM transactions WHERE {date_f} AND Country IN ('{country_list}')
""")

rev       = float(kpis["revenue"][0])
orders    = int(kpis["orders"][0])
customers = int(kpis["customers"][0])
aov       = float(kpis["aov"][0])
ret_rate  = float(kpis["return_rate"][0])

components.html(f"""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@600;700&family=Inter:wght@400;500&display=swap');
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 14px;
    padding: 4px 2px;
  }}
  .kpi-card {{
    background: rgba(255,255,255,0.025);
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 16px;
    padding: 20px 18px;
    position: relative;
    overflow: hidden;
    transition: all 0.3s ease;
    cursor: default;
  }}
  .kpi-card::before {{
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    opacity: 0;
    transition: opacity 0.3s;
  }}
  .kpi-card:hover {{ transform: translateY(-3px); border-color: rgba(0,212,255,0.3); box-shadow: 0 12px 40px rgba(0,212,255,0.08); }}
  .kpi-card:hover::before {{ opacity: 1; }}
  .kpi-card:nth-child(1)::before {{ background: linear-gradient(90deg,#00d4ff,#7c3aed); }}
  .kpi-card:nth-child(2)::before {{ background: linear-gradient(90deg,#7c3aed,#f59e0b); }}
  .kpi-card:nth-child(3)::before {{ background: linear-gradient(90deg,#f59e0b,#10b981); }}
  .kpi-card:nth-child(4)::before {{ background: linear-gradient(90deg,#10b981,#00d4ff); }}
  .kpi-card:nth-child(5)::before {{ background: linear-gradient(90deg,#ef4444,#f59e0b); }}
  .kpi-label {{
    font-family: 'Inter', sans-serif;
    font-size: 10px;
    font-weight: 700;
    color: #475569;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin-bottom: 8px;
  }}
  .kpi-value {{
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.7rem;
    font-weight: 700;
    color: #f1f5f9;
    line-height: 1;
    margin-bottom: 4px;
  }}
  .kpi-sub {{
    font-family: 'Inter', sans-serif;
    font-size: 11px;
    color: #334155;
  }}
  .kpi-icon {{
    position: absolute;
    top: 16px; right: 16px;
    font-size: 1.2rem;
    opacity: 0.4;
  }}
  body {{ margin: 0; background: transparent; }}
</style>

<div class="kpi-grid">
  <div class="kpi-card">
    <div class="kpi-icon">💰</div>
    <div class="kpi-label">Total Revenue</div>
    <div class="kpi-value" id="k-rev">£0</div>
    <div class="kpi-sub">gross sales</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-icon">🧾</div>
    <div class="kpi-label">Orders</div>
    <div class="kpi-value" id="k-ord">0</div>
    <div class="kpi-sub">invoices</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-icon">👤</div>
    <div class="kpi-label">Customers</div>
    <div class="kpi-value" id="k-cus">0</div>
    <div class="kpi-sub">unique buyers</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-icon">🛒</div>
    <div class="kpi-label">Avg Order Value</div>
    <div class="kpi-value" id="k-aov">£0</div>
    <div class="kpi-sub">per invoice</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-icon">↩️</div>
    <div class="kpi-label">Return Rate</div>
    <div class="kpi-value" id="k-ret">0%</div>
    <div class="kpi-sub">of all transactions</div>
  </div>
</div>

<script>
function animate(id, end, fmt) {{
  const el = document.getElementById(id);
  const dur = 1400, s = performance.now();
  (function step(now) {{
    const t = Math.min((now - s) / dur, 1);
    const e = 1 - Math.pow(1 - t, 4);
    el.textContent = fmt(end * e);
    if (t < 1) requestAnimationFrame(step);
    else el.textContent = fmt(end);
  }})(s);
}}
const fmt0 = n => '£' + Math.round(n).toLocaleString('en-GB');
const fmtN = n => Math.round(n).toLocaleString('en-GB');
const fmt2 = n => '£' + n.toFixed(2);
const fmtP = n => n.toFixed(1) + '%';

animate('k-rev', {rev},  fmt0);
animate('k-ord', {orders}, fmtN);
animate('k-cus', {customers}, fmtN);
animate('k-aov', {aov},  fmt2);
animate('k-ret', {ret_rate}, fmtP);
</script>
""", height=130)

st.divider()

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📈  Revenue",
    "👥  Customer Segments",
    "📦  Product Intelligence",
    "⚡  Price Elasticity",
    "💡  Recommendations",
    "🔮  Forecast",
])

# ─────────────────────────────────────────────────────────────────────────────
# TAB 1 · Revenue
# ─────────────────────────────────────────────────────────────────────────────
with tab1:
    st.markdown('<span class="badge badge-blue">Revenue Overview</span>', unsafe_allow_html=True)

    monthly = q(f"""
        WITH base AS (
            SELECT DATE_TRUNC('month', InvoiceDate)::DATE AS month,
                   Country, SUM(LineRevenue) AS revenue,
                   COUNT(DISTINCT "Customer ID") AS customers
            FROM transactions WHERE {base_f}
            GROUP BY 1, 2
        )
        SELECT month, Country, ROUND(revenue,2) AS revenue, customers,
               ROUND(100.0*(revenue - LAG(revenue) OVER (PARTITION BY Country ORDER BY month))
                     / NULLIF(LAG(revenue) OVER (PARTITION BY Country ORDER BY month),0),1) AS mom_pct
        FROM base ORDER BY month, revenue DESC
    """)

    fig1 = px.line(monthly, x="month", y="revenue", color="Country",
                   color_discrete_sequence=PALETTE)
    themed(fig1, "Monthly Revenue by Country")
    fig1.update_traces(line_width=2.5)
    st.plotly_chart(fig1, use_container_width=True)

    col_a, col_b = st.columns(2)
    with col_a:
        top_prod = q(f"""
            SELECT Description_clean, ROUND(SUM(LineRevenue),2) AS revenue
            FROM transactions WHERE {base_f}
            GROUP BY Description_clean ORDER BY revenue DESC LIMIT 15
        """)
        fig2 = px.bar(top_prod, x="revenue", y="Description_clean", orientation="h",
                      color="revenue", color_continuous_scale=[[0,"#1e3a5f"],[1,CYAN]])
        themed(fig2, "Top 15 Products by Revenue")
        fig2.update_layout(yaxis={"categoryorder":"total ascending"}, coloraxis_showscale=False)
        st.plotly_chart(fig2, use_container_width=True)

    with col_b:
        crev = q(f"""
            SELECT Country, ROUND(SUM(LineRevenue),2) AS revenue
            FROM transactions WHERE {base_f}
            GROUP BY Country ORDER BY revenue DESC LIMIT 10
        """)
        fig3 = px.pie(crev, values="revenue", names="Country",
                      color_discrete_sequence=PALETTE, hole=0.45)
        themed(fig3, "Revenue Share by Country")
        fig3.update_traces(textposition="inside", textinfo="percent+label",
                           marker=dict(line=dict(color="#070c18", width=2)))
        st.plotly_chart(fig3, use_container_width=True)

    st.download_button("⬇ Download monthly data", monthly.to_csv(index=False), "revenue_monthly.csv", "text/csv")

# ─────────────────────────────────────────────────────────────────────────────
# TAB 2 · Customer Segments
# ─────────────────────────────────────────────────────────────────────────────
with tab2:
    st.markdown('<span class="badge badge-purple">RFM + CLV Analysis</span>', unsafe_allow_html=True)

    with st.spinner("Computing RFM & CLV..."):
        rfm_df  = compute_rfm(con, str(end_d))
        seg_df  = segment_summary(rfm_df)
        clv_df  = compute_clv(con)
        clv_sum = clv_summary(clv_df)

    champions = int(seg_df[seg_df["rfm_label"]=="Champion"]["customer_count"].sum())
    at_risk   = int(seg_df[seg_df["rfm_label"]=="At Risk"]["customer_count"].sum())
    lost      = int(seg_df[seg_df["rfm_label"]=="Lost"]["customer_count"].sum())

    st.markdown(f"""
    <div class="insight-row">
      <div class="insight-card">🏆 <strong>{champions:,} Champion customers</strong> — buying frequently and recently. Protect their experience.</div>
      <div class="insight-card">⚠️ <strong>{at_risk:,} At Risk customers</strong> — haven't purchased recently. Target with re-engagement campaign.</div>
      <div class="insight-card">💀 <strong>{lost:,} Lost customers</strong> — inactive for 300+ days on average. Consider win-back offers.</div>
    </div>
    """, unsafe_allow_html=True)

    col_a, col_b = st.columns(2)
    with col_a:
        fig4 = px.bar(seg_df, x="rfm_label", y="customer_count", color="rfm_label",
                      text="customer_count", color_discrete_sequence=PALETTE)
        themed(fig4, "Customers per Segment")
        fig4.update_traces(textposition="outside", marker_line_width=0)
        fig4.update_layout(showlegend=False, xaxis_title="", yaxis_title="Customers")
        st.plotly_chart(fig4, use_container_width=True)

    with col_b:
        fig5 = px.pie(seg_df, values="pct_of_customers", names="rfm_label",
                      color_discrete_sequence=PALETTE, hole=0.5)
        themed(fig5, "Segment Share (%)")
        fig5.update_traces(textposition="inside", textinfo="percent+label",
                           marker=dict(line=dict(color="#070c18", width=2)))
        st.plotly_chart(fig5, use_container_width=True)

    fig6 = px.scatter(seg_df, x="avg_recency", y="avg_monetary",
                      size="customer_count", color="rfm_label",
                      hover_name="rfm_label",
                      hover_data={"avg_frequency":":.1f","customer_count":True},
                      color_discrete_sequence=PALETTE)
    themed(fig6, "Segment Map — Recency vs Avg Spend (bubble = customer count)")
    fig6.update_layout(xaxis_title="Avg Days Since Last Purchase", yaxis_title="Avg Spend (£)")
    st.plotly_chart(fig6, use_container_width=True)

    st.divider()
    st.markdown('<span class="badge badge-amber">Customer Lifetime Value</span>', unsafe_allow_html=True)

    col_a, col_b = st.columns(2)
    with col_a:
        fig7 = px.bar(clv_sum, x="clv_tier", y="total_revenue",
                      color="clv_tier", text_auto=".2s",
                      color_discrete_sequence=[RED, AMBER, GREEN])
        themed(fig7, "Total Revenue by CLV Tier")
        fig7.update_layout(showlegend=False, xaxis_title="", yaxis_title="Revenue (£)")
        st.plotly_chart(fig7, use_container_width=True)

    with col_b:
        fig8 = px.histogram(clv_df, x="clv", nbins=60,
                            color_discrete_sequence=[PURPLE])
        themed(fig8, "CLV Distribution")
        fig8.update_layout(xaxis_title="CLV (£)", yaxis_title="Customers",
                           bargap=0.05)
        fig8.update_traces(marker_line_width=0)
        st.plotly_chart(fig8, use_container_width=True)

    st.download_button("⬇ Download RFM data", rfm_df.to_csv(index=False), "rfm.csv", "text/csv")

# ─────────────────────────────────────────────────────────────────────────────
# TAB 3 · Product Intelligence
# ─────────────────────────────────────────────────────────────────────────────
with tab3:
    st.markdown('<span class="badge badge-green">ABC-XYZ Classification</span>', unsafe_allow_html=True)

    with st.spinner("Computing ABC-XYZ..."):
        abc_df  = compute_abc_xyz(con)
        abc_sum = abc_xyz_summary(abc_df)

    col_a, col_b = st.columns(2)
    with col_a:
        fig9 = px.bar(abc_sum, x="abc_xyz", y="product_count",
                      color="abc_xyz", text="product_count",
                      color_discrete_sequence=PALETTE)
        themed(fig9, "Products per ABC-XYZ Class")
        fig9.update_traces(textposition="outside", marker_line_width=0)
        fig9.update_layout(showlegend=False, xaxis_title="", yaxis_title="Products")
        st.plotly_chart(fig9, use_container_width=True)

    with col_b:
        fig10 = px.bar(abc_sum, x="abc_xyz", y="total_revenue",
                       color="abc_xyz", text_auto=".2s",
                       color_discrete_sequence=PALETTE)
        themed(fig10, "Revenue per ABC-XYZ Class")
        fig10.update_layout(showlegend=False, xaxis_title="", yaxis_title="Revenue (£)")
        st.plotly_chart(fig10, use_container_width=True)

    fig11 = px.scatter(abc_df.dropna(subset=["cv"]),
                       x="total_revenue", y="cv",
                       color="abc_xyz", hover_name="Description_clean",
                       color_discrete_sequence=PALETTE, log_x=True)
    themed(fig11, "Revenue vs Demand Variability — each dot is a product")
    fig11.update_layout(xaxis_title="Total Revenue (£) — log scale",
                        yaxis_title="Coefficient of Variation (CV)")
    fig11.update_traces(marker=dict(size=7, line=dict(width=0.5, color="#070c18")))
    st.plotly_chart(fig11, use_container_width=True)

    st.markdown("""
| Class | Revenue | Demand | Action |
|---|---|---|---|
| **AX** | High | Stable | Goldmine — protect price, never stock out |
| **AY** | High | Variable | Watch seasonality, price carefully |
| **AZ** | High | Unpredictable | Investigate — high risk |
| **BX** | Mid | Stable | Monitor and maintain |
| **CZ** | Low | Unpredictable | Consider discontinuing |
""")
    st.download_button("⬇ Download ABC-XYZ data", abc_df.to_csv(index=False), "abc_xyz.csv", "text/csv")

# ─────────────────────────────────────────────────────────────────────────────
# TAB 4 · Price Elasticity
# ─────────────────────────────────────────────────────────────────────────────
with tab4:
    st.markdown('<span class="badge badge-blue">Price Sensitivity Analysis</span>', unsafe_allow_html=True)
    st.caption("Negative score = elastic (raise price → demand falls). Positive = inelastic / premium.")

    with st.spinner("Computing elasticity..."):
        el_df = compute_elasticity(con, str(start_d), str(end_d), selected)

    col_a, col_b = st.columns([2, 1])
    with col_a:
        conf_filter = st.multiselect("Confidence", ["High","Medium","Low"], default=["High","Medium"])
    with col_b:
        top_n = st.slider("Top N products", 20, 300, 150)

    filtered = el_df[el_df["confidence"].isin(conf_filter)].head(top_n)

    fig12 = px.scatter(filtered, x="avg_price", y="elasticity_score",
                       color="elasticity_label", size="avg_monthly_qty",
                       hover_name="Description_clean",
                       hover_data={"months_observed":True,"confidence":True},
                       color_discrete_map={
                           "High Elasticity":     RED,
                           "Moderate Elasticity": AMBER,
                           "Inelastic / Premium": GREEN,
                       })
    themed(fig12, "Price vs Elasticity Score — bubble size = avg monthly quantity")
    fig12.add_hline(y=0, line_dash="dot", line_color="rgba(255,255,255,0.15)",
                    annotation_text="Neutral", annotation_font_color="#475569")
    fig12.update_layout(xaxis_title="Avg Price (£)", yaxis_title="Elasticity Score")
    fig12.update_traces(marker=dict(line=dict(width=0.5, color="#070c18"), opacity=0.85))
    st.plotly_chart(fig12, use_container_width=True)

    c1, c2, c3 = st.columns(3)
    c1.metric("🔴 High Elasticity",     len(el_df[el_df["elasticity_label"]=="High Elasticity"]))
    c2.metric("🟡 Moderate Elasticity", len(el_df[el_df["elasticity_label"]=="Moderate Elasticity"]))
    c3.metric("🟢 Inelastic / Premium", len(el_df[el_df["elasticity_label"]=="Inelastic / Premium"]))

    st.dataframe(
        filtered[["Description_clean","elasticity_score","avg_price",
                  "avg_monthly_qty","months_observed","confidence","elasticity_label"]],
        use_container_width=True,
        column_config={
            "Description_clean": "Product",
            "elasticity_score":  st.column_config.NumberColumn("Elasticity", format="%.3f"),
            "avg_price":         st.column_config.NumberColumn("Avg Price", format="£%.2f"),
            "avg_monthly_qty":   st.column_config.NumberColumn("Qty/Month",  format="%.0f"),
        },
    )
    st.download_button("⬇ Download elasticity data", el_df.to_csv(index=False), "elasticity.csv", "text/csv")

# ─────────────────────────────────────────────────────────────────────────────
# TAB 5 · Recommendations
# ─────────────────────────────────────────────────────────────────────────────
with tab5:
    st.markdown('<span class="badge badge-amber">AI Price Recommendations</span>', unsafe_allow_html=True)
    st.caption("Based on elasticity + confidence. Impact = estimated revenue change from a 10% price move.")

    with st.spinner("Computing recommendations..."):
        rec_df = compute_price_recommendations(el_df)

    action_opts   = rec_df["suggested_action"].unique().tolist()
    action_filter = st.multiselect("Filter by action", action_opts, default=action_opts)
    rec_f = rec_df[rec_df["suggested_action"].isin(action_filter)]

    col_a, col_b = st.columns(2)
    with col_a:
        fig13 = px.pie(rec_f, names="suggested_action",
                       color_discrete_sequence=PALETTE, hole=0.45)
        themed(fig13, "Recommended Actions Distribution")
        fig13.update_traces(textposition="inside", textinfo="percent+label",
                            marker=dict(line=dict(color="#070c18", width=2)))
        st.plotly_chart(fig13, use_container_width=True)

    with col_b:
        top_imp = rec_f.nlargest(15, "revenue_impact_10pct")
        fig14 = px.bar(top_imp, x="revenue_impact_10pct", y="Description_clean",
                       orientation="h",
                       color="revenue_impact_10pct",
                       color_continuous_scale=[[0, RED],[0.5,"#1e3a5f"],[1, GREEN]])
        themed(fig14, "Top 15 by Revenue Impact (10% price move)")
        fig14.update_layout(yaxis={"categoryorder":"total ascending"},
                            xaxis_title="Revenue Impact (£)", yaxis_title="",
                            coloraxis_showscale=False)
        st.plotly_chart(fig14, use_container_width=True)

    st.dataframe(
        rec_f,
        use_container_width=True,
        column_config={
            "Description_clean":    "Product",
            "elasticity_score":     st.column_config.NumberColumn("Elasticity", format="%.3f"),
            "avg_price":            st.column_config.NumberColumn("Avg Price",  format="£%.2f"),
            "revenue_impact_10pct": st.column_config.NumberColumn("Impact (£)", format="£%.2f"),
        },
    )
    st.download_button("⬇ Download recommendations", rec_f.to_csv(index=False), "recommendations.csv", "text/csv")

# ─────────────────────────────────────────────────────────────────────────────
# TAB 6 · Forecast
# ─────────────────────────────────────────────────────────────────────────────
with tab6:
    st.markdown('<span class="badge badge-purple">Prophet Forecasting</span>', unsafe_allow_html=True)

    forecast_country = st.selectbox("Select country", selected)

    with st.spinner(f"Running Prophet model for {forecast_country}..."):
        result = compute_forecast(con, forecast_country)

    hist = result["history"]
    fore = result["forecast"]

    fig15 = go.Figure()
    fig15.add_trace(go.Scatter(
        x=hist["date"], y=hist["revenue"], name="Historical",
        line=dict(color=CYAN, width=2.5),
        fill="tozeroy", fillcolor="rgba(0,212,255,0.04)",
    ))
    fig15.add_trace(go.Scatter(
        x=fore["date"], y=fore["forecast"], name="Forecast",
        line=dict(color=AMBER, width=2.5, dash="dash"),
    ))
    fig15.add_trace(go.Scatter(
        x=pd.concat([fore["date"], fore["date"][::-1]]),
        y=pd.concat([fore["upper_bound"], fore["lower_bound"][::-1]]),
        fill="toself", fillcolor="rgba(245,158,11,0.08)",
        line=dict(color="rgba(0,0,0,0)"),
        name="Confidence interval",
    ))
    themed(fig15, f"Revenue Forecast — {forecast_country}")
    fig15.update_layout(
        xaxis_title="Month", yaxis_title="Revenue (£)",
        hovermode="x unified",
        legend=dict(orientation="h", y=1.05, x=0),
    )
    st.plotly_chart(fig15, use_container_width=True)

    future_only = fore[fore["date"] > hist["date"].max()].copy()
    future_only["date"] = pd.to_datetime(future_only["date"]).dt.strftime("%B %Y")

    st.markdown("**Next 3 months forecast:**")
    st.dataframe(
        future_only.rename(columns={
            "date":"Month", "forecast":"Forecast (£)",
            "lower_bound":"Low Estimate (£)", "upper_bound":"High Estimate (£)"
        }),
        use_container_width=True, hide_index=True,
    )
    st.download_button("⬇ Download forecast", fore.to_csv(index=False), "forecast.csv", "text/csv")
