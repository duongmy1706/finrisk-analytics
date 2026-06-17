"""
FinRisk Analytics Platform — Main Streamlit Dashboard
=======================================================
Multi-page professional dashboard for financial risk analytics.
"""

import streamlit as st
import sqlite3
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json
import sys
from pathlib import Path

# ─────────────────────────────────────────────
# Page Config (MUST be first Streamlit call)
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="FinRisk Analytics Platform",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'About': "FinRisk Analytics — Financial Risk Management & Fraud Detection Platform"
    }
)

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

# ─────────────────────────────────────────────
# Global CSS — Dark Premium Theme
# ─────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

    /* ── Root variables ── */
    :root {
        --bg-primary:    #0a0e1a;
        --bg-secondary:  #0f1628;
        --bg-card:       #141c30;
        --bg-card-hover: #1a2540;
        --border:        rgba(99, 179, 237, 0.15);
        --accent-blue:   #3b82f6;
        --accent-cyan:   #06b6d4;
        --accent-purple: #8b5cf6;
        --accent-green:  #10b981;
        --accent-red:    #ef4444;
        --accent-orange: #f59e0b;
        --text-primary:  #e2e8f0;
        --text-secondary:#94a3b8;
        --text-muted:    #64748b;
    }

    /* ── Global styles ── */
    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, sans-serif !important;
        background-color: var(--bg-primary) !important;
        color: var(--text-primary) !important;
    }

    .main { background-color: var(--bg-primary) !important; }
    .block-container { padding: 1rem 2rem 2rem !important; }

    /* ── Sidebar ── */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0a1628 0%, #0f1e3d 100%) !important;
        border-right: 1px solid var(--border) !important;
    }
    [data-testid="stSidebar"] * { color: var(--text-primary) !important; }

    /* ── Metric cards ── */
    [data-testid="metric-container"] {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
        padding: 1rem !important;
        transition: all 0.2s ease !important;
    }
    [data-testid="metric-container"]:hover {
        background: var(--bg-card-hover) !important;
        border-color: var(--accent-blue) !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 25px rgba(59, 130, 246, 0.15) !important;
    }
    [data-testid="stMetricValue"] {
        font-size: 1.8rem !important;
        font-weight: 700 !important;
        color: var(--text-primary) !important;
    }
    [data-testid="stMetricLabel"] {
        color: var(--text-secondary) !important;
        font-size: 0.85rem !important;
    }

    /* ── Headers ── */
    h1 { 
        font-size: 2.2rem !important; 
        font-weight: 800 !important;
        background: linear-gradient(135deg, #3b82f6, #06b6d4) !important;
        -webkit-background-clip: text !important;
        -webkit-text-fill-color: transparent !important;
    }
    h2 { font-size: 1.4rem !important; font-weight: 600 !important; color: var(--text-primary) !important; }
    h3 { font-size: 1.1rem !important; font-weight: 600 !important; color: var(--text-secondary) !important; }

    /* ── Dataframes ── */
    [data-testid="stDataFrame"] { border-radius: 12px !important; overflow: hidden !important; }
    .dataframe { background: var(--bg-card) !important; }
    .dataframe th { background: #1e2d50 !important; color: var(--accent-cyan) !important; }
    .dataframe td { color: var(--text-primary) !important; }

    /* ── Buttons ── */
    .stButton > button {
        background: linear-gradient(135deg, #3b82f6, #1d4ed8) !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        transition: all 0.2s ease !important;
    }
    .stButton > button:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 20px rgba(59, 130, 246, 0.4) !important;
    }

    /* ── Inputs ── */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea,
    .stSelectbox > div > div > select,
    .stNumberInput > div > div > input {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: 8px !important;
        color: var(--text-primary) !important;
    }

    /* ── Tabs ── */
    .stTabs [data-baseweb="tab-list"] {
        background: var(--bg-card) !important;
        border-radius: 10px !important;
        padding: 4px !important;
    }
    .stTabs [data-baseweb="tab"] {
        color: var(--text-secondary) !important;
        border-radius: 8px !important;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #3b82f6, #1d4ed8) !important;
        color: white !important;
    }

    /* ── Custom cards ── */
    .kpi-card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 16px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        transition: all 0.3s ease;
    }
    .kpi-card:hover {
        border-color: var(--accent-blue);
        box-shadow: 0 10px 30px rgba(59, 130, 246, 0.1);
        transform: translateY(-3px);
    }
    .stat-number {
        font-size: 2.5rem;
        font-weight: 800;
        line-height: 1;
    }
    .stat-label {
        font-size: 0.85rem;
        color: var(--text-secondary);
        margin-top: 0.5rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    /* ── Alert banners ── */
    .alert-red    { background: rgba(239,68,68,0.1); border: 1px solid rgba(239,68,68,0.3); border-radius: 10px; padding: 1rem; }
    .alert-green  { background: rgba(16,185,129,0.1); border: 1px solid rgba(16,185,129,0.3); border-radius: 10px; padding: 1rem; }
    .alert-yellow { background: rgba(245,158,11,0.1); border: 1px solid rgba(245,158,11,0.3); border-radius: 10px; padding: 1rem; }
    .alert-blue   { background: rgba(59,130,246,0.1); border: 1px solid rgba(59,130,246,0.3); border-radius: 10px; padding: 1rem; }

    /* ── Chat styles ── */
    .chat-message-user {
        background: linear-gradient(135deg, #1e3a5f, #1d4ed8);
        border-radius: 18px 18px 4px 18px;
        padding: 0.8rem 1.2rem;
        margin: 0.5rem 0;
        max-width: 80%;
        margin-left: auto;
        text-align: right;
    }
    .chat-message-bot {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 18px 18px 18px 4px;
        padding: 0.8rem 1.2rem;
        margin: 0.5rem 0;
        max-width: 85%;
    }
    .chat-avatar { font-size: 1.5rem; margin-right: 0.5rem; }

    /* ── Scrollbar ── */
    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: var(--bg-primary); }
    ::-webkit-scrollbar-thumb { background: #334155; border-radius: 3px; }
    ::-webkit-scrollbar-thumb:hover { background: #475569; }

    /* ── Code blocks ── */
    code { 
        font-family: 'JetBrains Mono', monospace !important;
        background: #1e2d50 !important;
        border-radius: 4px !important;
        padding: 2px 6px !important;
        color: var(--accent-cyan) !important;
    }
    pre { background: #0d1926 !important; border-radius: 10px !important; }

    /* ── Progress bars ── */
    .stProgress > div > div > div { background: linear-gradient(90deg, #3b82f6, #06b6d4) !important; }
    
    /* ── Divider ── */
    hr { border-color: var(--border) !important; }
    
    /* ── Expander ── */
    .streamlit-expanderHeader {
        background: var(--bg-card) !important;
        border-radius: 8px !important;
        color: var(--text-primary) !important;
    }
    
    /* ── Plotly chart backgrounds ── */
    .js-plotly-plot .plotly { background: transparent !important; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# Data Loading (cached)
# ─────────────────────────────────────────────
BASE_DIR = Path(__file__).parent.parent

@st.cache_resource
def get_db_connection():
    db_path = BASE_DIR / 'data' / 'finrisk.db'
    if not db_path.exists():
        return None
    return sqlite3.connect(str(db_path), check_same_thread=False)

@st.cache_data(ttl=300)
def load_transactions(limit=None):
    conn = get_db_connection()
    if conn is None: return pd.DataFrame()
    q = "SELECT * FROM transactions"
    if limit: q += f" LIMIT {limit}"
    return pd.read_sql_query(q, conn)

@st.cache_data(ttl=300)
def load_kpis():
    conn = get_db_connection()
    if conn is None: return {}
    q = """
    SELECT 
        COUNT(*) total_tx,
        SUM(amount) total_volume,
        SUM(is_fraud) total_fraud,
        SUM(CASE WHEN is_fraud=1 THEN amount END) fraud_volume,
        COUNT(DISTINCT customer_id) active_customers,
        COUNT(DISTINCT merchant_id) active_merchants,
        AVG(amount) avg_tx_amount,
        ROUND(SUM(is_fraud)*100.0/COUNT(*), 3) fraud_rate
    FROM transactions
    """
    row = pd.read_sql_query(q, conn).iloc[0]
    return row.to_dict()

@st.cache_data(ttl=300)
def load_model_results():
    path = BASE_DIR / 'data' / 'processed' / 'model_results.csv'
    if not path.exists(): return None
    return pd.read_csv(path)

@st.cache_data(ttl=300)
def load_feature_importance():
    path = BASE_DIR / 'data' / 'processed' / 'feature_importance.csv'
    if not path.exists(): return None
    return pd.read_csv(path)


# ─────────────────────────────────────────────
# Plotly Theme
# ─────────────────────────────────────────────
PLOTLY_LAYOUT = dict(
    template='plotly_dark',
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(14,22,40,0.6)',
    font=dict(family='Inter', color='#e2e8f0'),
    title_font=dict(size=16, color='#e2e8f0'),
    legend=dict(bgcolor='rgba(0,0,0,0.3)', borderwidth=0),
    margin=dict(t=50, b=30, l=30, r=20),
    xaxis=dict(gridcolor='rgba(99,179,237,0.1)', linecolor='rgba(99,179,237,0.2)'),
    yaxis=dict(gridcolor='rgba(99,179,237,0.1)', linecolor='rgba(99,179,237,0.2)'),
)

COLOR_PALETTE = ['#3b82f6', '#06b6d4', '#8b5cf6', '#10b981', '#f59e0b', '#ef4444', '#ec4899']


# ─────────────────────────────────────────────
# Sidebar Navigation
# ─────────────────────────────────────────────
def render_sidebar():
    with st.sidebar:
        # Logo
        st.markdown("""
        <div style='text-align:center; padding: 1rem 0 1.5rem;'>
            <div style='font-size: 3rem;'>🛡️</div>
            <div style='font-size: 1.3rem; font-weight: 800; 
                        background: linear-gradient(135deg, #3b82f6, #06b6d4);
                        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
                        margin-top: 0.5rem;'>FinRisk Analytics</div>
            <div style='font-size: 0.75rem; color: #64748b; margin-top: 0.25rem;'>
                Financial Risk Management Platform
            </div>
        </div>
        <hr style='border-color: rgba(99,179,237,0.15); margin: 0.5rem 0 1rem;'/>
        """, unsafe_allow_html=True)
        
        pages = {
            "📊 Executive Summary":    "executive",
            "💳 Transaction Analytics": "transactions",
            "🚨 Fraud Detection":       "fraud",
            "🤖 ML Risk Models":        "models",
            "🎯 Risk Scoring":          "scoring",
            "🗄️ SQL Explorer":          "sql",
            "🧠 AI Chatbot":            "chatbot",
        }
        
        if 'current_page' not in st.session_state:
            st.session_state.current_page = 'executive'
        
        for label, page_id in pages.items():
            is_active = st.session_state.current_page == page_id
            btn_style = "primary" if is_active else "secondary"
            if st.button(label, key=f"nav_{page_id}", use_container_width=True, type=btn_style):
                if st.session_state.current_page != page_id:
                    # Xóa widget states của trang cũ để tránh conflict
                    for _k in ['viz_y', 'viz_type', 'active_sql']:
                        st.session_state.pop(_k, None)
                    st.session_state.current_page = page_id
                st.rerun()
        
        st.markdown("<hr/>", unsafe_allow_html=True)
        
        # Status badges
        db_path = BASE_DIR / 'data' / 'finrisk.db'
        proc_path = BASE_DIR / 'data' / 'processed' / 'model_results.csv'
        
        db_status = "✅ Connected" if db_path.exists() else "❌ No Database"
        ml_status = "✅ Models Ready" if proc_path.exists() else "⚠️ Not Trained"
        
        try:
            import requests
            resp = requests.get("http://localhost:11434/api/tags", timeout=2)
            ai_status = "✅ Online" if resp.status_code == 200 else "❌ Offline"
        except:
            ai_status = "❌ Offline"
        
        st.markdown(f"""
        <div style='font-size: 0.8rem; color: #64748b;'>
            <div style='margin-bottom: 0.4rem;'>📦 Database: <span style='color: #10b981;'>{db_status}</span></div>
            <div style='margin-bottom: 0.4rem;'>🤖 ML Models: <span style='color: #f59e0b;'>{ml_status}</span></div>
            <div style='margin-bottom: 0.4rem;'>🧠 Ollama AI: <span style='color: {"#10b981" if "✅" in ai_status else "#ef4444"};'>{ai_status}</span></div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<hr/>", unsafe_allow_html=True)
        
        # Quick setup
        if not db_path.exists():
            st.warning("⚡ Database not found")
            if st.button("🚀 Generate Data", use_container_width=True, type="primary"):
                with st.spinner("Generating 150K transactions..."):
                    import subprocess
                    result = subprocess.run(
                        ['python', 'src/etl/generate_data.py'],
                        cwd=str(BASE_DIR), capture_output=True, text=True
                    )
                    if result.returncode == 0:
                        st.success("✅ Data generated!")
                        st.cache_data.clear()
                        st.rerun()
                    else:
                        st.error(f"Error: {result.stderr[:200]}")
        
        if db_path.exists() and not proc_path.exists():
            if st.button("🔬 Train ML Models", use_container_width=True):
                with st.spinner("Training 4 ML models... (~2 min)"):
                    import subprocess
                    result = subprocess.run(
                        ['python', 'src/models/risk_models.py'],
                        cwd=str(BASE_DIR), capture_output=True, text=True
                    )
                    if result.returncode == 0:
                        st.success("✅ Models trained!")
                        st.cache_data.clear()
                        st.rerun()
                    else:
                        st.error(f"Error: {result.stderr[:300]}")
        
        st.markdown("""
        <div style='font-size: 0.7rem; color: #475569; text-align: center; margin-top: 1rem;'>
            v1.0 · Built for Data Analyst Portfolio<br/>
            Risk Management · Fraud Detection
        </div>
        """, unsafe_allow_html=True)
    
    return st.session_state.current_page


# ─────────────────────────────────────────────
# PAGE 1: Executive Summary
# ─────────────────────────────────────────────
def page_executive():
    st.markdown("# 📊 Executive Risk Dashboard")
    st.markdown("<p style='color: #64748b; margin-top: -0.5rem;'>Real-time financial risk overview • Updated live</p>", unsafe_allow_html=True)
    
    conn = get_db_connection()
    if conn is None:
        st.error("❌ Database not found. Generate data first using the sidebar button.")
        return
    
    kpis = load_kpis()
    
    # ── KPI Row 1 ──
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("💳 Total Transactions", f"{int(kpis.get('total_tx', 0)):,}")
    with col2:
        st.metric("💰 Total Volume", f"${kpis.get('total_volume', 0):,.0f}")
    with col3:
        st.metric("🚨 Fraud Cases", f"{int(kpis.get('total_fraud', 0)):,}",
                  delta=f"{kpis.get('fraud_rate', 0):.2f}% rate", delta_color="inverse")
    with col4:
        st.metric("💸 Fraud Volume", f"${kpis.get('fraud_volume', 0):,.0f}")
    
    st.markdown("<br/>", unsafe_allow_html=True)
    
    col5, col6, col7, col8 = st.columns(4)
    with col5:
        st.metric("👥 Active Customers", f"{int(kpis.get('active_customers', 0)):,}")
    with col6:
        st.metric("🏪 Active Merchants", f"{int(kpis.get('active_merchants', 0)):,}")
    with col7:
        st.metric("💳 Avg Transaction", f"${kpis.get('avg_tx_amount', 0):.2f}")
    with col8:
        recovery = (1 - kpis.get('fraud_volume', 1) / max(1, kpis.get('total_volume', 1))) * 100
        st.metric("✅ Clean Volume %", f"{recovery:.1f}%")
    
    st.markdown("<br/>", unsafe_allow_html=True)
    
    # ── Charts Row ──
    col_a, col_b = st.columns([1.5, 1])
    
    with col_a:
        # Monthly trend
        trend_df = pd.read_sql_query("""
            SELECT strftime('%Y-%m', timestamp) AS period,
                   COUNT(*) AS tx_count,
                   SUM(amount) AS volume,
                   SUM(is_fraud) AS fraud_count
            FROM transactions GROUP BY period ORDER BY period
        """, conn)
        
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Bar(
            x=trend_df['period'], y=trend_df['tx_count'],
            name='Transactions', marker_color='rgba(59,130,246,0.6)',
            marker_line_color='#3b82f6', marker_line_width=1
        ), secondary_y=False)
        fig.add_trace(go.Scatter(
            x=trend_df['period'], y=trend_df['fraud_count'],
            name='Fraud Cases', line=dict(color='#ef4444', width=2),
            mode='lines+markers', marker=dict(size=6)
        ), secondary_y=True)
        fig.update_layout(title='📈 Monthly Transaction & Fraud Trend', **PLOTLY_LAYOUT)
        fig.update_yaxes(title_text='Transactions', secondary_y=False)
        fig.update_yaxes(title_text='Fraud Cases', secondary_y=True)
        st.plotly_chart(fig, use_container_width=True)
    
    with col_b:
        # Fraud by category donut
        cat_df = pd.read_sql_query("""
            SELECT merchant_category AS category,
                   SUM(is_fraud) AS fraud_count
            FROM transactions GROUP BY merchant_category
            ORDER BY fraud_count DESC LIMIT 8
        """, conn)
        fig2 = px.pie(cat_df, values='fraud_count', names='category',
                      title='🍩 Fraud by Category', hole=0.55,
                      color_discrete_sequence=COLOR_PALETTE)
        fig2.update_layout(**PLOTLY_LAYOUT)
        fig2.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig2, use_container_width=True)
    
    # ── Row 2 ──
    col_c, col_d = st.columns(2)
    
    with col_c:
        # Hourly fraud heatmap
        hourly_df = pd.read_sql_query("""
            SELECT hour, day_of_week,
                   ROUND(SUM(is_fraud)*100.0/COUNT(*), 2) AS fraud_rate
            FROM transactions GROUP BY hour, day_of_week
        """, conn)
        
        pivot = hourly_df.pivot(index='day_of_week', columns='hour', values='fraud_rate').fillna(0)
        day_names = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        
        fig3 = px.imshow(
            pivot, labels=dict(x='Hour of Day', y='Day of Week', color='Fraud Rate %'),
            x=[str(h) for h in range(24)],
            y=day_names[:len(pivot)],
            color_continuous_scale='RdBu_r',
            title='🔥 Fraud Rate Heatmap (Hour × Day)',
            aspect='auto'
        )
        fig3.update_layout(**PLOTLY_LAYOUT)
        st.plotly_chart(fig3, use_container_width=True)
    
    with col_d:
        # Risk tier distribution
        risk_df = pd.read_sql_query("""
            SELECT risk_tier,
                   COUNT(*) AS tx_count,
                   SUM(is_fraud) AS fraud_count,
                   ROUND(SUM(is_fraud)*100.0/COUNT(*), 2) AS fraud_rate
            FROM transactions GROUP BY risk_tier
        """, conn)
        
        fig4 = px.bar(risk_df, x='risk_tier', y='fraud_rate',
                      color='fraud_rate', title='🏷️ Fraud Rate by Customer Risk Tier',
                      color_continuous_scale='RdYlGn_r',
                      text='fraud_rate')
        fig4.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
        fig4.update_layout(**PLOTLY_LAYOUT)
        st.plotly_chart(fig4, use_container_width=True)


# ─────────────────────────────────────────────
# PAGE 2: Transaction Analytics
# ─────────────────────────────────────────────
def page_transactions():
    st.markdown("# 💳 Transaction Analytics")
    st.markdown("<p style='color: #64748b; margin-top: -0.5rem;'>Deep-dive into transaction patterns and customer behavior</p>", unsafe_allow_html=True)
    
    conn = get_db_connection()
    if conn is None:
        st.error("❌ Database not found.")
        return
    
    # Filters
    with st.expander("🔧 Filters", expanded=True):
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            categories = pd.read_sql_query("SELECT DISTINCT merchant_category FROM transactions", conn)['merchant_category'].tolist()
            sel_cats = st.multiselect("Category", categories, default=categories[:3] if len(categories) >= 3 else categories)
        with col2:
            fraud_filter = st.selectbox("Transaction Type", ["All", "Legitimate Only", "Fraud Only"])
        with col3:
            min_amt = float(pd.read_sql_query("SELECT MIN(amount) FROM transactions", conn).iloc[0,0])
            max_amt = float(pd.read_sql_query("SELECT MAX(amount) FROM transactions", conn).iloc[0,0])
            amt_range = st.slider("Amount Range ($)", min_amt, min(max_amt, 5000.0), (min_amt, 1000.0))
        with col4:
            limit = st.select_slider("Records to show", options=[1000, 5000, 10000, 25000, 50000], value=10000)
    
    # Build query
    fraud_clause = ""
    if fraud_filter == "Legitimate Only": fraud_clause = "AND is_fraud = 0"
    elif fraud_filter == "Fraud Only": fraud_clause = "AND is_fraud = 1"
    
    cat_clause = ""
    if sel_cats:
        cats_str = "','".join(sel_cats)
        cat_clause = f"AND merchant_category IN ('{cats_str}')"
    
    query = f"""
        SELECT * FROM transactions
        WHERE amount BETWEEN {amt_range[0]} AND {amt_range[1]}
        {fraud_clause} {cat_clause}
        LIMIT {limit}
    """
    df = pd.read_sql_query(query, conn)
    
    if df.empty:
        st.warning("⚠️ No transactions match the filters. Try adjusting the filters.")
        return
    
    # Đảm bảo types đúng
    df['is_fraud'] = df['is_fraud'].astype(int)
    df['credit_utilization'] = df['credit_utilization'].fillna(0).clip(lower=0)

    col_a, col_b = st.columns(2)

    with col_a:
        # Amount distribution
        df_plot = df.copy()
        df_plot['Loại GD'] = df_plot['is_fraud'].map({0: '✅ Hợp lệ', 1: '🚨 Gian lận'})
        fig = px.histogram(df_plot, x='amount', color='Loại GD',
                           color_discrete_map={'✅ Hợp lệ': '#3b82f6', '🚨 Gian lận': '#ef4444'},
                           nbins=80, title='💰 Transaction Amount Distribution',
                           labels={'amount': 'Amount ($)'},
                           barmode='overlay', opacity=0.75)
        fig.update_layout(**PLOTLY_LAYOUT)
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        # Scatter: credit score vs amount — is_fraud phải là string để dùng màu rời rạc
        sample = df.sample(min(3000, len(df))).copy()
        sample['util_size'] = (sample['credit_utilization'].abs() * 100 + 1).clip(lower=1, upper=100)
        sample['Fraud'] = sample['is_fraud'].map({0: '✅ Hợp lệ', 1: '🚨 Gian lận'})
        fig2 = px.scatter(sample, x='credit_score', y='amount',
                          color='Fraud', size='util_size',
                          color_discrete_map={'✅ Hợp lệ': '#3b82f6', '🚨 Gian lận': '#ef4444'},
                          title='🎯 Credit Score vs Amount',
                          opacity=0.65, size_max=18,
                          category_orders={'Fraud': ['✅ Hợp lệ', '🚨 Gian lận']})
        fig2.update_layout(**PLOTLY_LAYOUT)
        st.plotly_chart(fig2, use_container_width=True)

    col_c, col_d = st.columns(2)

    with col_c:
        # Category volume — hiện tất cả categories đã chọn
        cat_vol = df.groupby('merchant_category').agg(
            total_volume=('amount', 'sum'),
            tx_count=('amount', 'count'),
            fraud_count=('is_fraud', 'sum')
        ).reset_index().sort_values('total_volume', ascending=True)

        fig3 = px.bar(cat_vol, x='total_volume', y='merchant_category',
                      orientation='h', title='🏪 Volume by Merchant Category',
                      color='fraud_count', color_continuous_scale='RdYlGn_r',
                      text='tx_count',
                      labels={'total_volume': 'Total Volume ($)', 'merchant_category': 'Category'})
        fig3.update_traces(texttemplate='%{text:,} tx', textposition='outside')
        fig3.update_layout(**PLOTLY_LAYOUT, height=max(300, len(cat_vol) * 42))
        st.plotly_chart(fig3, use_container_width=True)

    with col_d:
        # Cross-border vs domestic
        cross_df = df.groupby(['is_cross_border', 'is_fraud']).size().reset_index(name='count')
        cross_df['type'] = cross_df['is_cross_border'].map({0: 'Domestic', 1: 'Cross-Border'})
        cross_df['status'] = cross_df['is_fraud'].map({0: 'Legitimate', 1: 'Fraud'})
        
        fig4 = px.bar(cross_df, x='type', y='count', color='status', barmode='group',
                      color_discrete_map={'Legitimate': '#3b82f6', 'Fraud': '#ef4444'},
                      title='🌍 Domestic vs Cross-Border Transactions')
        fig4.update_layout(**PLOTLY_LAYOUT)
        st.plotly_chart(fig4, use_container_width=True)
    
    # Data Table
    st.markdown("### 📋 Transaction Records")
    display_cols = ['transaction_id', 'customer_id', 'merchant_category', 'amount',
                    'timestamp', 'is_fraud', 'credit_score', 'is_cross_border', 'risk_tier']
    # Chỉ lấy columns tồn tại
    display_cols = [c for c in display_cols if c in df.columns]
    def highlight_fraud(row):
        return ['background-color: rgba(239,68,68,0.15)' if row.get('is_fraud', 0) == 1 else '' for _ in row]
    st.dataframe(
        df[display_cols].style.apply(highlight_fraud, axis=1),
        use_container_width=True,
        height=350
    )


# ─────────────────────────────────────────────
# PAGE 3: Fraud Detection
# ─────────────────────────────────────────────
def page_fraud():
    st.markdown("# 🚨 Fraud Detection Analysis")
    st.markdown("<p style='color: #64748b; margin-top: -0.5rem;'>Advanced fraud pattern analysis using SQL & statistical methods</p>", unsafe_allow_html=True)
    
    conn = get_db_connection()
    if conn is None:
        st.error("❌ Database not found.")
        return
    
    tab1, tab2, tab3 = st.tabs(["📊 Fraud Patterns", "🏪 Merchant Risk", "👤 Customer Risk"])
    
    with tab1:
        col1, col2 = st.columns(2)
        
        with col1:
            # Hourly fraud trend
            hourly = pd.read_sql_query("""
                SELECT hour,
                       COUNT(*) AS total_tx,
                       SUM(is_fraud) AS fraud_count,
                       ROUND(SUM(is_fraud)*100.0/COUNT(*), 2) AS fraud_rate,
                       ROUND(AVG(amount), 2) AS avg_amount
                FROM transactions GROUP BY hour ORDER BY hour
            """, conn)
            
            fig = make_subplots(specs=[[{"secondary_y": True}]])
            fig.add_trace(go.Bar(x=hourly['hour'], y=hourly['total_tx'],
                                 name='Total Tx', marker_color='rgba(59,130,246,0.4)'), secondary_y=False)
            fig.add_trace(go.Scatter(x=hourly['hour'], y=hourly['fraud_rate'],
                                     name='Fraud Rate %', line=dict(color='#ef4444', width=3),
                                     mode='lines+markers', marker=dict(size=8)), secondary_y=True)
            fig.update_layout(title='⏰ Fraud Rate by Hour of Day', **PLOTLY_LAYOUT)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Amount box plot (fraud vs legit)
            sample_df = pd.read_sql_query("""
                SELECT amount, is_fraud, merchant_category
                FROM transactions
                WHERE amount < 2000
                ORDER BY RANDOM() LIMIT 5000
            """, conn)
            
            fig2 = px.box(sample_df, x='merchant_category', y='amount', color='is_fraud',
                          color_discrete_map={0: '#3b82f6', 1: '#ef4444'},
                          title='📦 Amount Distribution: Fraud vs Legitimate',
                          labels={'is_fraud': 'Is Fraud'})
            fig2.update_layout(**PLOTLY_LAYOUT, xaxis_tickangle=45)
            st.plotly_chart(fig2, use_container_width=True)
        
        # RFM Segmentation
        rfm_df = pd.read_sql_query("""
            WITH rfm AS (
                SELECT customer_id,
                       JULIANDAY('2025-01-01') - JULIANDAY(MAX(timestamp)) AS recency,
                       COUNT(*) AS frequency,
                       SUM(amount) AS monetary
                FROM transactions WHERE is_fraud = 0
                GROUP BY customer_id
            )
            SELECT
                CASE 
                    WHEN recency <= 30 AND frequency >= 20 THEN 'Champions'
                    WHEN recency <= 60 AND frequency >= 10 THEN 'Loyal'
                    WHEN recency <= 30 AND frequency < 5 THEN 'Recent'
                    WHEN recency > 300 AND frequency >= 10 THEN 'At Risk'
                    WHEN recency > 300 THEN 'Hibernating'
                    ELSE 'Regular'
                END AS segment,
                COUNT(*) AS customers,
                ROUND(AVG(monetary), 2) AS avg_clv,
                ROUND(AVG(recency), 1) AS avg_recency
            FROM rfm GROUP BY segment ORDER BY avg_clv DESC
        """, conn)
        
        col3, col4 = st.columns(2)
        with col3:
            fig3 = px.treemap(rfm_df, path=['segment'], values='customers',
                              color='avg_clv', color_continuous_scale='Blues',
                              title='🌳 Customer RFM Segmentation Treemap')
            fig3.update_layout(**PLOTLY_LAYOUT)
            st.plotly_chart(fig3, use_container_width=True)
        
        with col4:
            fig4 = px.scatter(rfm_df, x='avg_recency', y='avg_clv',
                              size='customers', color='segment', text='segment',
                              title='🎯 RFM: Recency vs CLV', size_max=60,
                              color_discrete_sequence=COLOR_PALETTE)
            fig4.update_traces(textposition='top center')
            fig4.update_layout(**PLOTLY_LAYOUT)
            st.plotly_chart(fig4, use_container_width=True)
    
    with tab2:
        merchant_risk = pd.read_sql_query("""
            SELECT t.merchant_id, m.merchant_name, m.category,
                   CASE WHEN m.is_online THEN 'Online' ELSE 'Physical' END AS type,
                   COUNT(*) AS total_tx,
                   SUM(t.is_fraud) AS fraud_count,
                   ROUND(SUM(t.is_fraud)*100.0/COUNT(*), 2) AS fraud_rate,
                   ROUND(SUM(t.amount), 2) AS total_volume,
                   ROUND(AVG(t.amount), 2) AS avg_ticket,
                   ROUND(
                       (SUM(t.is_fraud)*100.0/COUNT(*)) * 0.5 +
                       (CASE WHEN m.is_online THEN 15 ELSE 0 END)
                   , 1) AS risk_score
            FROM transactions t
            JOIN merchants m ON t.merchant_id = m.merchant_id
            GROUP BY t.merchant_id HAVING total_tx >= 15
            ORDER BY fraud_rate DESC LIMIT 30
        """, conn)
        
        col1, col2 = st.columns(2)
        with col1:
            fig = px.scatter(merchant_risk, x='total_volume', y='fraud_rate',
                             size='total_tx', color='risk_score',
                             hover_name='merchant_name', text='category',
                             title='💎 Merchant Risk Matrix (Bubble Chart)',
                             color_continuous_scale='RdYlGn_r',
                             size_max=40)
            fig.update_layout(**PLOTLY_LAYOUT)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            risk_by_cat = pd.read_sql_query("""
                SELECT merchant_category,
                       ROUND(SUM(is_fraud)*100.0/COUNT(*), 2) AS fraud_rate,
                       COUNT(*) AS tx_count
                FROM transactions GROUP BY merchant_category ORDER BY fraud_rate DESC
            """, conn)
            fig2 = px.bar(risk_by_cat, x='fraud_rate', y='merchant_category',
                          orientation='h', color='fraud_rate',
                          color_continuous_scale='RdYlGn_r',
                          title='📊 Fraud Rate by Category (Ranked)',
                          text='fraud_rate')
            fig2.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
            fig2.update_layout(**PLOTLY_LAYOUT)
            st.plotly_chart(fig2, use_container_width=True)
        
        st.markdown("### 🏪 High-Risk Merchants (Top 30)")
        st.dataframe(merchant_risk, use_container_width=True, height=300)
    
    with tab3:
        cust_risk = pd.read_sql_query("""
            WITH stats AS (
                SELECT customer_id,
                       COUNT(*) AS total_tx,
                       SUM(is_fraud) AS fraud_count,
                       SUM(amount) AS total_spend,
                       AVG(amount) AS avg_amount,
                       SUM(is_cross_border) AS cross_border,
                       SUM(is_night) AS night_tx,
                       credit_score, risk_tier
                FROM transactions GROUP BY customer_id
            )
            SELECT *, 
                   ROUND(fraud_count*100.0/total_tx, 2) AS fraud_rate,
                   ROUND(fraud_count*15.0/total_tx + cross_border*5.0/total_tx, 2) AS risk_score
            FROM stats WHERE total_tx >= 5
            ORDER BY risk_score DESC LIMIT 50
        """, conn)
        
        fig = px.scatter(cust_risk, x='credit_score', y='fraud_rate',
                         size='total_spend', color='risk_tier',
                         title='👤 Customer Risk: Credit Score vs Fraud Rate',
                         color_discrete_sequence=COLOR_PALETTE,
                         size_max=30, opacity=0.8,
                         hover_data=['customer_id', 'total_tx', 'fraud_count'])
        fig.update_layout(**PLOTLY_LAYOUT)
        st.plotly_chart(fig, use_container_width=True)
        
        st.markdown("### 👤 High-Risk Customers (Top 50)")
        st.dataframe(cust_risk, use_container_width=True, height=300)


# ─────────────────────────────────────────────
# PAGE 4: ML Models
# ─────────────────────────────────────────────
def page_models():
    st.markdown("# 🤖 Machine Learning Risk Models")
    st.markdown("<p style='color: #64748b; margin-top: -0.5rem;'>Model performance comparison • AUC-ROC • KS Statistic • Gini Coefficient</p>", unsafe_allow_html=True)
    
    results = load_model_results()
    feat_imp = load_feature_importance()
    
    if results is None:
        st.markdown("""
        <div class='alert-yellow'>
            <b>⚠️ Models not trained yet</b><br/>
            Click <b>"🔬 Train ML Models"</b> in the sidebar to train all 4 models.<br/>
            Training takes approximately 2–3 minutes.
        </div>
        """, unsafe_allow_html=True)
        
        # Show architecture diagram
        st.markdown("### 🏗️ Model Architecture")
        st.markdown("""
        | Model | Type | Strengths | Use Case |
        |---|---|---|---|
        | **Logistic Regression** | Supervised | Interpretable, fast baseline | Business explainability |
        | **Random Forest** | Ensemble | Robust, handles non-linearity | Feature importance |
        | **XGBoost** ⭐ | Gradient Boosting | Highest accuracy, handles imbalance | Primary production model |
        | **Isolation Forest** | Unsupervised | No labels needed, anomaly detection | New fraud patterns |
        """)
        return
    
    # ── Model Comparison ──
    best_idx = results['auc_roc'].idxmax()
    best_model = results.loc[best_idx, 'model']
    
    st.markdown(f"""
    <div class='alert-green'>
        🏆 <b>Best Performing Model: {best_model}</b> — 
        AUC-ROC: {results.loc[best_idx, 'auc_roc']:.4f} | 
        KS: {results.loc[best_idx, 'ks_statistic']:.4f} | 
        Gini: {results.loc[best_idx, 'gini_coefficient']:.4f}
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("<br/>", unsafe_allow_html=True)
    
    # KPI metrics per model
    cols = st.columns(len(results))
    for idx, (_, row) in enumerate(results.iterrows()):
        with cols[idx]:
            color = "#10b981" if row['model'] == best_model else "#3b82f6"
            st.markdown(f"""
            <div class='kpi-card' style='border-color: {color}40;'>
                <div style='color: {color}; font-weight: 700; font-size: 0.9rem; margin-bottom: 0.5rem;'>
                    {"⭐ " if row['model'] == best_model else ""}{row['model']}
                </div>
                <div style='display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; font-size: 0.8rem;'>
                    <div><span style='color: #64748b;'>AUC-ROC</span><br/><b style='color: {color};'>{row['auc_roc']:.4f}</b></div>
                    <div><span style='color: #64748b;'>KS Stat</span><br/><b>{row['ks_statistic']:.4f}</b></div>
                    <div><span style='color: #64748b;'>Gini</span><br/><b>{row['gini_coefficient']:.4f}</b></div>
                    <div><span style='color: #64748b;'>F1</span><br/><b>{row['f1_score']:.4f}</b></div>
                </div>
                <div style='margin-top: 0.8rem; font-size: 0.75rem; color: #64748b;'>
                    Precision: {row['precision']:.3f} | Recall: {row['recall']:.3f}<br/>
                    TP: {row['true_positives']:,} | FP: {row['false_positives']:,}
                </div>
            </div>
            """, unsafe_allow_html=True)
    
    st.markdown("<br/>", unsafe_allow_html=True)
    
    col_a, col_b = st.columns(2)
    
    with col_a:
        # AUC comparison radar
        metrics = ['auc_roc', 'ks_statistic', 'gini_coefficient', 'precision', 'recall', 'f1_score']
        metric_labels = ['AUC-ROC', 'KS Stat', 'Gini', 'Precision', 'Recall', 'F1']
        
        fig = go.Figure()
        for _, row in results.iterrows():
            values = [row[m] for m in metrics]
            fig.add_trace(go.Scatterpolar(
                r=values + [values[0]],
                theta=metric_labels + [metric_labels[0]],
                fill='toself', name=row['model'],
                opacity=0.6,
                line=dict(width=2)
            ))
        fig.update_layout(
            polar=dict(
                radialaxis=dict(visible=True, range=[0, 1], gridcolor='rgba(99,179,237,0.2)'),
                angularaxis=dict(gridcolor='rgba(99,179,237,0.2)'),
                bgcolor='rgba(14,22,40,0.6)'
            ),
            title='🕸️ Model Performance Radar',
            **{k: v for k, v in PLOTLY_LAYOUT.items() if k not in ['xaxis', 'yaxis']}
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col_b:
        # Metrics bar comparison
        metrics_df = results.melt(id_vars=['model'],
                                  value_vars=['auc_roc', 'ks_statistic', 'gini_coefficient', 'f1_score'],
                                  var_name='Metric', value_name='Value')
        
        fig2 = px.bar(metrics_df, x='model', y='Value', color='Metric',
                      barmode='group', title='📊 Model Metrics Comparison',
                      color_discrete_sequence=COLOR_PALETTE,
                      text='Value')
        fig2.update_traces(texttemplate='%{text:.3f}', textposition='outside')
        fig2.update_layout(**PLOTLY_LAYOUT)
        st.plotly_chart(fig2, use_container_width=True)
    
    # Feature Importance
    if feat_imp is not None:
        st.markdown("### 🔑 XGBoost Feature Importance (Top 15)")
        top_feats = feat_imp.head(15).sort_values('importance')
        fig3 = px.bar(top_feats, x='importance', y='feature',
                      orientation='h', title='Feature Importance',
                      color='importance', color_continuous_scale='Blues',
                      text='importance')
        fig3.update_traces(texttemplate='%{text:.4f}', textposition='outside')
        fig3.update_layout(**PLOTLY_LAYOUT, height=500)
        st.plotly_chart(fig3, use_container_width=True)
    
    # Detailed results table
    st.markdown("### 📋 Full Model Results")
    st.dataframe(results.style.highlight_max(
        subset=['auc_roc', 'ks_statistic', 'gini_coefficient', 'f1_score'],
        color='rgba(16,185,129,0.3)'
    ), use_container_width=True)


# ─────────────────────────────────────────────
# PAGE 5: Risk Scoring
# ─────────────────────────────────────────────
def page_scoring():
    st.markdown("# 🎯 Real-Time Transaction Risk Scoring")
    st.markdown("<p style='color: #64748b; margin-top: -0.5rem;'>Enter transaction details to get instant risk assessment</p>", unsafe_allow_html=True)
    
    col_form, col_result = st.columns([1, 1])
    
    with col_form:
        st.markdown("### 📝 Transaction Details")
        
        with st.form("risk_scoring_form"):
            amount = st.number_input("💵 Transaction Amount ($)", min_value=0.01, max_value=50000.0, value=250.0, step=10.0)
            category = st.selectbox("🏪 Merchant Category", [
                'grocery_pos', 'gas_transport', 'home', 'entertainment', 'food_dining',
                'health_fitness', 'personal_care', 'shopping_net', 'shopping_pos',
                'travel', 'kids_pets', 'misc_net', 'misc_pos', 'education'
            ])
            
            col1, col2 = st.columns(2)
            with col1:
                credit_score = st.slider("📊 Credit Score", 300, 850, 680)
                is_online = st.checkbox("🌐 Online Transaction")
            with col2:
                credit_limit = st.number_input("💳 Credit Limit ($)", min_value=500, max_value=100000, value=10000, step=500)
                is_cross_border = st.checkbox("🌍 Cross-Border")
            
            col3, col4 = st.columns(2)
            with col3:
                hour = st.slider("⏰ Hour of Day", 0, 23, 14)
                annual_income = st.number_input("💰 Annual Income ($)", min_value=10000, max_value=500000, value=60000, step=5000)
            with col4:
                account_age = st.slider("📅 Account Age (days)", 30, 3650, 365)
                is_night = hour < 6 or hour >= 22
            
            submitted = st.form_submit_button("🔍 Assess Risk", use_container_width=True, type="primary")
    
    with col_result:
        if submitted:
            # Calculate risk score using rule-based + statistical model
            risk_factors = {}
            risk_score = 0
            
            # Factor 1: Amount anomaly
            cat_avgs = {
                'grocery_pos': 85, 'gas_transport': 65, 'home': 220, 'entertainment': 95,
                'food_dining': 55, 'health_fitness': 120, 'personal_care': 75,
                'shopping_net': 180, 'shopping_pos': 130, 'travel': 380,
                'kids_pets': 90, 'misc_net': 95, 'misc_pos': 70, 'education': 350,
            }
            cat_avg = cat_avgs.get(category, 100)
            amt_ratio = amount / cat_avg
            if amt_ratio > 5:
                risk_score += 30; risk_factors['High Amount'] = f"${amount:.0f} ({amt_ratio:.1f}x category avg)"
            elif amt_ratio > 2:
                risk_score += 15; risk_factors['Elevated Amount'] = f"${amount:.0f} ({amt_ratio:.1f}x avg)"
            elif amount < 5:
                risk_score += 20; risk_factors['Micro Amount'] = f"${amount:.2f} (possible test transaction)"
            
            # Factor 2: High-risk category
            high_risk_cats = ['misc_net', 'travel', 'shopping_net']
            if category in high_risk_cats:
                risk_score += 20; risk_factors['High-Risk Category'] = category
            
            # Factor 3: Online + Cross-border
            if is_online and is_cross_border:
                risk_score += 25; risk_factors['Online Cross-Border'] = "High-risk combination"
            elif is_cross_border:
                risk_score += 10; risk_factors['Cross-Border'] = "International transaction"
            elif is_online:
                risk_score += 10; risk_factors['Online Transaction'] = "Card-not-present"
            
            # Factor 4: Night transaction
            if is_night:
                risk_score += 10; risk_factors['Night Transaction'] = f"Hour {hour} (unusual hours)"
            
            # Factor 5: Credit score
            if credit_score < 500:
                risk_score += 20; risk_factors['Very Poor Credit'] = f"Score: {credit_score}"
            elif credit_score < 580:
                risk_score += 12; risk_factors['Poor Credit'] = f"Score: {credit_score}"
            elif credit_score < 670:
                risk_score += 5; risk_factors['Fair Credit'] = f"Score: {credit_score}"
            
            # Factor 6: High utilization
            utilization = amount / max(1, credit_limit)
            if utilization > 0.8:
                risk_score += 15; risk_factors['High Utilization'] = f"{utilization*100:.0f}% of credit limit"
            elif utilization > 0.5:
                risk_score += 7; risk_factors['Moderate Utilization'] = f"{utilization*100:.0f}%"
            
            # Factor 7: New account
            if account_age < 90:
                risk_score += 15; risk_factors['New Account'] = f"Only {account_age} days old"
            
            risk_score = min(100, risk_score)
            
            # Risk Level
            if risk_score >= 70:
                level = "CRITICAL"; level_color = "#ef4444"; level_bg = "rgba(239,68,68,0.15)"
                recommendation = "🔴 **BLOCK / MANUAL REVIEW REQUIRED** — Do not process without verification"
                action = "Block Transaction"
            elif risk_score >= 50:
                level = "HIGH"; level_color = "#f59e0b"; level_bg = "rgba(245,158,11,0.15)"
                recommendation = "🟡 **STEP-UP AUTHENTICATION** — Request OTP or callback confirmation"
                action = "Require OTP"
            elif risk_score >= 30:
                level = "MEDIUM"; level_color = "#06b6d4"; level_bg = "rgba(6,182,212,0.15)"
                recommendation = "🔵 **MONITOR** — Flag for review, proceed with caution"
                action = "Flag & Monitor"
            else:
                level = "LOW"; level_color = "#10b981"; level_bg = "rgba(16,185,129,0.15)"
                recommendation = "🟢 **APPROVE** — Low risk, proceed normally"
                action = "Approve"
            
            # Gauge chart
            fig = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=risk_score,
                domain={'x': [0, 1], 'y': [0, 1]},
                title={'text': "Risk Score", 'font': {'size': 18, 'color': '#e2e8f0'}},
                number={'font': {'size': 48, 'color': level_color}, 'suffix': '/100'},
                gauge={
                    'axis': {'range': [0, 100], 'tickwidth': 1, 'tickcolor': '#64748b'},
                    'bar': {'color': level_color, 'thickness': 0.3},
                    'bgcolor': '#0f1628',
                    'borderwidth': 2,
                    'bordercolor': '#1e2d50',
                    'steps': [
                        {'range': [0, 30], 'color': 'rgba(16,185,129,0.2)'},
                        {'range': [30, 50], 'color': 'rgba(6,182,212,0.2)'},
                        {'range': [50, 70], 'color': 'rgba(245,158,11,0.2)'},
                        {'range': [70, 100], 'color': 'rgba(239,68,68,0.2)'},
                    ],
                    'threshold': {'line': {'color': level_color, 'width': 4}, 'thickness': 0.8, 'value': risk_score}
                }
            ))
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#e2e8f0', family='Inter'),
                height=280, margin=dict(t=20, b=20, l=20, r=20)
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Risk Level Badge
            st.markdown(f"""
            <div style='background: {level_bg}; border: 2px solid {level_color}40; 
                        border-radius: 12px; padding: 1.5rem; text-align: center; margin-bottom: 1rem;'>
                <div style='font-size: 2rem; font-weight: 800; color: {level_color};'>⚠️ {level} RISK</div>
                <div style='font-size: 0.9rem; color: #94a3b8; margin-top: 0.5rem;'>
                    {recommendation}
                </div>
                <div style='margin-top: 1rem;'>
                    <span style='background: {level_color}; color: white; padding: 6px 20px; 
                                 border-radius: 20px; font-weight: 700; font-size: 0.9rem;'>
                        {action}
                    </span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Risk Factors
            if risk_factors:
                st.markdown("### 🔍 Risk Factors Identified")
                for factor, detail in risk_factors.items():
                    st.markdown(f"- **{factor}**: `{detail}`")
        
        else:
            st.markdown("""
            <div class='alert-blue'>
                <b>ℹ️ How to use:</b><br/>
                Fill in the transaction details on the left and click <b>"Assess Risk"</b> 
                to get an instant risk score with detailed factor analysis.
                <br/><br/>
                The scoring engine evaluates:<br/>
                • Transaction amount anomaly<br/>
                • Merchant category risk level<br/>
                • Cross-border & online flags<br/>
                • Customer credit profile<br/>
                • Behavioral risk indicators
            </div>
            """, unsafe_allow_html=True)


# ─────────────────────────────────────────────
# PAGE 6: SQL Explorer
# ─────────────────────────────────────────────
def page_sql():
    st.markdown("# 🗄️ Interactive SQL Explorer")
    st.markdown("<p style='color: #64748b; margin-top: -0.5rem;'>Run custom SQL queries directly on the financial database</p>", unsafe_allow_html=True)
    
    conn = get_db_connection()
    if conn is None:
        st.error("❌ Database not found.")
        return
    
    # Sample queries
    sys.path.insert(0, str(BASE_DIR / 'src'))
    try:
        from sql.advanced_queries import QUERIES
        sample_queries = {name: q.strip() for name, q in QUERIES.items()}
    except:
        sample_queries = {}
    
    if 'sql_editor' not in st.session_state:
        st.session_state.sql_editor = """-- FinRisk Analytics SQL Editor
-- Try the advanced queries from the left panel!

SELECT 
    merchant_category,
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS fraud_count,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 2) AS fraud_rate_pct,
    ROUND(AVG(amount), 2) AS avg_amount,
    ROUND(SUM(amount), 2) AS total_volume
FROM transactions
GROUP BY merchant_category
ORDER BY fraud_rate_pct DESC;"""
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.markdown("### 📚 Pre-built Queries")
        
        # Schema viewer
        with st.expander("📊 Database Schema"):
            tables = pd.read_sql_query("SELECT name FROM sqlite_master WHERE type='table' OR type='view'", conn)
            for table in tables['name'].tolist():
                schema = pd.read_sql_query(f"PRAGMA table_info({table})", conn)
                st.markdown(f"**`{table}`**")
                st.dataframe(schema[['name', 'type']], use_container_width=True, height=150)
        
        if sample_queries:
            selected_query = st.selectbox(
                "Select a pre-built query:",
                options=list(sample_queries.keys()),
                format_func=lambda x: x.replace('_', ' ').title()
            )
            if st.button("📥 Load Query", use_container_width=True):
                st.session_state.sql_editor = sample_queries[selected_query]
                st.rerun()
    
    with col2:
        st.markdown("### ✏️ SQL Editor")
        
        sql_input = st.text_area(
            "SQL Query:",
            value=st.session_state.sql_editor,
            height=200,
            help="Write your SQL query here. All standard SQLite functions are supported."
        )
        st.session_state.sql_editor = sql_input
        
        col_run, col_clear, col_export = st.columns(3)
        with col_run:
            run_clicked = st.button("▶️ Run Query", use_container_width=True, type="primary")
        with col_clear:
            if st.button("🗑️ Clear", use_container_width=True):
                st.session_state.sql_query = ""
                st.rerun()
        with col_export:
            export_clicked = st.button("📥 Export CSV", use_container_width=True)
        
        if run_clicked and sql_input.strip():
            try:
                with st.spinner("Running query..."):
                    result_df = pd.read_sql_query(sql_input, conn)
                
                st.success(f"✅ Query returned {len(result_df):,} rows in {len(result_df.columns)} columns")
                
                # Auto-visualize numeric results
                numeric_cols = result_df.select_dtypes(include=[np.number]).columns.tolist()
                cat_cols = result_df.select_dtypes(include=['object']).columns.tolist()
                
                if len(numeric_cols) >= 1 and len(cat_cols) >= 1 and len(result_df) <= 50:
                    with st.expander("📊 Auto-Visualization", expanded=True):
                        viz_col = st.selectbox("Y-axis:", numeric_cols)
                        fig = px.bar(result_df.head(25), x=cat_cols[0], y=viz_col,
                                     color=numeric_cols[0] if len(numeric_cols) > 1 else None,
                                     color_continuous_scale='Blues',
                                     title=f'{viz_col} by {cat_cols[0]}',
                                     text=viz_col)
                        fig.update_traces(texttemplate='%{text:,.1f}', textposition='outside')
                        fig.update_layout(**PLOTLY_LAYOUT, xaxis_tickangle=45)
                        st.plotly_chart(fig, use_container_width=True)
                
                st.dataframe(result_df, use_container_width=True, height=400)
                
                if export_clicked:
                    csv = result_df.to_csv(index=False)
                    st.download_button("⬇️ Download CSV", csv, "query_results.csv", "text/csv")
                    
            except Exception as e:
                st.error(f"❌ SQL Error: {str(e)}")


# ─────────────────────────────────────────────
# PAGE 7: AI Chatbot
# ─────────────────────────────────────────────
def page_chatbot():
    st.markdown("# 🧠 FinRisk AI Assistant")
    st.markdown("""
    <p style='color: #64748b; margin-top: -0.5rem;'>
        Powered by Ollama (Local LLM) • Multilingual • Context-aware about your project
    </p>
    """, unsafe_allow_html=True)
    
    sys.path.insert(0, str(BASE_DIR / 'src'))
    
    try:
        from chatbot.ollama_engine import FinRiskChatbot, is_ollama_running, get_available_models
        
        # Initialize chatbot
        if 'chatbot' not in st.session_state:
            with st.spinner("Initializing AI..."):
                st.session_state.chatbot = FinRiskChatbot()
        
        if 'chat_messages' not in st.session_state:
            st.session_state.chat_messages = []
        
        chatbot = st.session_state.chatbot
        status  = chatbot.get_status()
        
        # Status bar
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            ollama_up = is_ollama_running()
            st.metric("Ollama Status", "🟢 Online" if ollama_up else "🔴 Offline")
        with col2:
            st.metric("Active Model", status.get('model') or 'None')
        with col3:
            models = get_available_models()
            st.metric("Available Models", len(models))
        with col4:
            st.metric("Chat History", f"{len(st.session_state.chat_messages)} msgs")
        
        if not ollama_up:
            st.markdown("""
            <div class='alert-red'>
                <b>⚠️ Ollama is not running</b><br/><br/>
                <b>To start the AI chatbot:</b><br/>
                1. Install Ollama: <code>brew install ollama</code> (or download from <a href='https://ollama.com' style='color:#3b82f6;'>ollama.com</a>)<br/>
                2. Start server: <code>ollama serve</code><br/>
                3. Pull a model: <code>ollama pull llama3.2</code><br/>
                4. Refresh this page
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("<br/>", unsafe_allow_html=True)
        
        # Chat controls
        col_a, col_b, col_c = st.columns([3, 1, 1])
        with col_b:
            if models:
                sel_model = st.selectbox("Model", models, label_visibility="collapsed")
                chatbot.model = sel_model
        with col_c:
            if st.button("🗑️ Clear Chat", use_container_width=True):
                st.session_state.chat_messages = []
                chatbot.clear_history()
                st.rerun()
        
        # Quick prompts
        st.markdown("**💡 Quick questions:**")
        quick_cols = st.columns(4)
        quick_prompts = [
            "📊 Giải thích kết quả AUC-ROC",
            "🔍 Top fraud patterns in the data?",
            "💡 XGBoost vs Random Forest?",
            "📈 RFM analysis là gì?",
        ]
        for i, (col, prompt) in enumerate(zip(quick_cols, quick_prompts)):
            with col:
                if st.button(prompt, key=f"quick_{i}", use_container_width=True):
                    st.session_state.pending_message = prompt
        
        st.markdown("<hr/>", unsafe_allow_html=True)
        
        # Chat display
        chat_container = st.container()
        with chat_container:
            for msg in st.session_state.chat_messages:
                if msg['role'] == 'user':
                    st.markdown(f"""
                    <div style='display: flex; justify-content: flex-end; margin: 0.5rem 0;'>
                        <div class='chat-message-user'>
                            <span style='font-size: 0.9rem;'>{msg['content']}</span>
                        </div>
                        <span style='margin-left: 0.5rem; font-size: 1.5rem;'>👤</span>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown(f"""
                    <div style='display: flex; margin: 0.5rem 0;'>
                        <span style='margin-right: 0.5rem; font-size: 1.5rem;'>🤖</span>
                        <div class='chat-message-bot'>
                            {msg['content']}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
        
        # Input
        user_input = st.chat_input(
            "Ask me anything... (Hỏi gì cũng được, tiếng Việt hay tiếng Anh đều OK!)",
            key="chat_input"
        )
        
        # Handle quick prompts
        if hasattr(st.session_state, 'pending_message'):
            user_input = st.session_state.pending_message
            del st.session_state.pending_message
        
        if user_input and status['is_available']:
            st.session_state.chat_messages.append({'role': 'user', 'content': user_input})
            
            # Stream response
            with st.spinner("🤔 Thinking..."):
                full_response = ""
                response_placeholder = st.empty()
                
                for chunk in chatbot.chat_stream(user_input):
                    full_response += chunk
                    response_placeholder.markdown(f"""
                    <div style='display: flex; margin: 0.5rem 0;'>
                        <span style='margin-right: 0.5rem; font-size: 1.5rem;'>🤖</span>
                        <div class='chat-message-bot'>{full_response}▌</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                response_placeholder.empty()
                st.session_state.chat_messages.append({'role': 'assistant', 'content': full_response})
                st.rerun()
        
        elif user_input and not status['is_available']:
            msg = chatbot._get_unavailable_message(user_input)
            st.session_state.chat_messages.append({'role': 'user', 'content': user_input})
            st.session_state.chat_messages.append({'role': 'assistant', 'content': msg})
            st.rerun()
    
    except ImportError as e:
        st.error(f"Import error: {e}")
        st.info("Make sure you're running from the project root directory.")


# ─────────────────────────────────────────────
# Main App Router
# ─────────────────────────────────────────────
def main():
    current_page = render_sidebar()
    
    page_map = {
        'executive':    page_executive,
        'transactions': page_transactions,
        'fraud':        page_fraud,
        'models':       page_models,
        'scoring':      page_scoring,
        'sql':          page_sql,
        'chatbot':      page_chatbot,
    }
    
    page_fn = page_map.get(current_page, page_executive)
    page_fn()


if __name__ == "__main__":
    main()
