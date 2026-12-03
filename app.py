"""
Sales Analytics Dashboard
=========================
A professional Streamlit application for analyzing sales performance,
tracking revenue trends, and exploring product/regional breakdowns.

Author: Sales Analytics Dashboard
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO
from datetime import date, timedelta

# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Sales Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS for a dark, professional look
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    :root {
        --primary: #00d4aa;
        --secondary: #3a0ca3;
        --bg: #0e1117;
        --card-bg: #1a1c24;
        --card-bg-hover: #232530;
        --text: #f8fafc;
        --text-muted: #94a3b8;
        --border: #334155;
    }

    .stApp {
        background-color: var(--bg);
        color: var(--text);
    }

    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background-color: var(--card-bg);
    }

    [data-testid="stSidebar"] > div {
        padding-top: 2rem;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1400px;
    }

    /* Section titles */
    h1, h2, h3, .section-title {
        color: var(--text) !important;
        font-weight: 700;
        letter-spacing: -0.02em;
    }

    .section-title {
        font-size: 1.25rem;
        margin-bottom: 0.75rem;
        border-bottom: 2px solid var(--border);
        padding-bottom: 0.5rem;
    }

    /* KPI cards */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
        gap: 1.5rem;
        margin-bottom: 2.5rem;
    }

    .kpi-card {
        background: var(--card-bg);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 1.5rem;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }

    .kpi-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.3);
        border-color: var(--primary);
    }

    .kpi-label {
        font-size: 0.875rem;
        color: var(--text-muted);
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 0.5rem;
        font-weight: 600;
    }

    .kpi-value {
        font-size: 2rem;
        font-weight: 700;
        color: var(--text);
        line-height: 1.2;
    }

    .kpi-delta {
        font-size: 0.875rem;
        margin-top: 0.5rem;
        font-weight: 600;
    }

    .kpi-delta-up {
        color: #22c55e;
    }

    .kpi-delta-down {
        color: #ef4444;
    }

    .kpi-delta-neutral {
        color: var(--text-muted);
    }

    /* Table styling */
    .dataframe {
        font-size: 0.875rem !important;
    }

    /* Buttons */
    .stButton > button {
        background: var(--secondary);
        color: white;
        border: none;
        border-radius: 6px;
        padding: 0.5rem 1rem;
        font-weight: 600;
        transition: background 0.2s ease;
    }

    .stButton > button:hover {
        background: #4a1ac9;
    }

    .stDownloadButton > button {
        background: var(--primary);
        color: #000;
        border: none;
        border-radius: 6px;
        padding: 0.5rem 1rem;
        font-weight: 700;
    }

    .stDownloadButton > button:hover {
        background: #14b8a6;
    }

    /* Metric labels inside containers */
    .stMetric > div > div > div > span {
        color: var(--text-muted) !important;
    }

    /* Hide Streamlit branding */
    footer { visibility: hidden; }
    #MainMenu { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
REQUIRED_COLUMNS = ["order_id", "order_date", "customer_id", "product",
                    "category", "quantity", "unit_price", "region"]

EXPECTED_SCHEMA_EXPLANATION = """
Expected CSV column schema:

| Column | Type | Description |
|--------|------|-------------|
| order_id | string | Unique order identifier |
| order_date | date | Date the order was placed (YYYY-MM-DD) |
| customer_id | string | Unique customer identifier |
| product | string | Product name |
| category | string | Product category |
| quantity | integer | Number of units sold |
| unit_price | float | Price per unit |
| region | string | Sales region |

Your file must contain at least these eight columns. Additional columns are ignored.
"""

# ---------------------------------------------------------------------------
# Data loading & validation
# ---------------------------------------------------------------------------
@st.cache_data
def load_sample_data():
    """Load the bundled sample_sales.csv if it exists."""
    try:
        return pd.read_csv("sample_sales.csv")
    except FileNotFoundError:
        return None


def parse_uploaded_file(uploaded_file):
    """Read an uploaded CSV file into a DataFrame."""
    try:
        df = pd.read_csv(uploaded_file)
        return df, None
    except Exception as exc:
        return None, str(exc)


def validate_columns(df):
    """Return (is_valid, missing_columns)."""
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    return len(missing) == 0, missing


def clean_data(df):
    """Clean and validate the raw DataFrame.

    Returns (clean_df, quality_report).
    quality_report is a dict summarizing data quality findings.
    """
    df = df.copy()
    quality_report = {
        "original_rows": len(df),
        "dropped_missing_required": 0,
        "dropped_invalid_date": 0,
        "dropped_invalid_numeric": 0,
        "duplicates_removed": 0,
        "negative_quantities_fixed": 0,
        "invalid_prices_fixed": 0,
        "final_rows": 0,
        "missing_by_column": {},
    }

    # Missing required values — drop rows missing critical fields
    critical_cols = ["order_id", "order_date", "customer_id", "quantity",
                     "unit_price", "region", "category", "product"]
    before = len(df)
    df = df.dropna(subset=[c for c in critical_cols if c in df.columns])
    quality_report["dropped_missing_required"] = before - len(df)

    # Convert dates
    if "order_date" in df.columns:
        before = len(df)
        df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
        invalid_date_mask = df["order_date"].isna()
        quality_report["dropped_invalid_date"] = int(invalid_date_mask.sum())
        df = df.dropna(subset=["order_date"])

    # Convert numeric columns
    for col in ["quantity", "unit_price"]:
        if col in df.columns:
            before = len(df)
            df[col] = pd.to_numeric(df[col], errors="coerce")
            invalid_numeric = df[col].isna()
            quality_report["dropped_invalid_numeric"] += int(invalid_numeric.sum())
            df = df.dropna(subset=[col])

    # Fix negative quantities (clamp to 1 rather than discard)
    if "quantity" in df.columns:
        neg_mask = df["quantity"] <= 0
        quality_report["negative_quantities_fixed"] = int(neg_mask.sum())
        df.loc[neg_mask, "quantity"] = 1

    # Fix invalid prices (<= 0)
    if "unit_price" in df.columns:
        neg_price_mask = df["unit_price"] <= 0
        quality_report["invalid_prices_fixed"] = int(neg_price_mask.sum())
        df.loc[neg_price_mask, "unit_price"] = np.nan
        df = df.dropna(subset=["unit_price"])

    # Compute total_revenue if missing
    if "total_revenue" not in df.columns:
        df["total_revenue"] = df["quantity"] * df["unit_price"]
    else:
        # Recompute to ensure consistency
        df["total_revenue"] = df["quantity"] * df["unit_price"]

    # Duplicate detection
    before = len(df)
    duplicate_mask = df.duplicated(subset=["order_id", "order_date", "customer_id",
                                            "product", "category", "quantity",
                                            "unit_price", "region"], keep="first")
    quality_report["duplicates_removed"] = int(duplicate_mask.sum())
    df = df.drop_duplicates(subset=["order_id", "order_date", "customer_id",
                                    "product", "category", "quantity",
                                    "unit_price", "region"], keep="first")

    # Per-column missing counts (pre-cleanup for transparency)
    quality_report["missing_by_column"] = {
        col: int(df[col].isna().sum()) if col in df.columns else 0
        for col in REQUIRED_COLUMNS
    }

    quality_report["final_rows"] = len(df)
    return df, quality_report


def apply_filters(df, date_range, categories, regions, products):
    """Apply the sidebar filters to the dataframe."""
    filtered = df.copy()

    # Date range filter
    if date_range and len(date_range) == 2:
        start, end = date_range
        start_ts = pd.Timestamp(start)
        end_ts = pd.Timestamp(end) + timedelta(days=1) - pd.Timedelta(seconds=1)
        filtered = filtered[
            (filtered["order_date"] >= start_ts) &
            (filtered["order_date"] <= end_ts)
        ]

    # Category filter
    if categories:
        filtered = filtered[filtered["category"].isin(categories)]

    # Region filter
    if regions:
        filtered = filtered[filtered["region"].isin(regions)]

    # Product filter
    if products:
        filtered = filtered[filtered["product"].isin(products)]

    return filtered


# ---------------------------------------------------------------------------
# KPI helpers
# ---------------------------------------------------------------------------
def get_previous_period_mask(dates, current_start, current_end):
    """Return a boolean mask for the period immediately before the current one."""
    period_length = (current_end - current_start).days
    prev_end = current_start - pd.Timedelta(days=1)
    prev_start = prev_end - pd.Timedelta(days=period_length)
    return (dates >= prev_start) & (dates <= prev_end)


def format_currency(value):
    return f"${value:,.2f}"


def format_number(value):
    return f"{value:,.0f}"


def render_kpi(label, value, delta_value=None, delta_pct=None, delta_label=None,
               show_delta=True, currency=True):
    """Render a single KPI card."""
    if currency:
        value_str = format_currency(value)
    else:
        value_str = format_number(value)

    delta_html = ""
    if show_delta and delta_value is not None:
        if delta_pct is not None:
            direction = "up" if delta_pct >= 0 else "down"
            delta_class = f"kpi-delta-{direction}"
            arrow = "▲" if delta_pct >= 0 else "▼"
            delta_html = (
                f'<div class="kpi-delta {delta_class}">'
                f'{arrow} {abs(delta_pct):.1f}% vs previous period'
                f"</div>"
            )
        else:
            delta_html = (
                f'<div class="kpi-delta kpi-delta-neutral">'
                f"{delta_label}"
                f"</div>"
            )

    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value_str}</div>
            {delta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------
def monthly_revenue_chart(df):
    """Monthly revenue and order volume line chart."""
    if df.empty:
        return None

    df = df.copy()
    df["month"] = df["order_date"].dt.to_period("M").dt.to_timestamp()
    monthly = (
        df.groupby("month")
        .agg(revenue=("total_revenue", "sum"), orders=("order_id", "nunique"))
        .reset_index()
        .sort_values("month")
    )

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=monthly["month"],
            y=monthly["revenue"],
            mode="lines+markers",
            name="Revenue",
            line=dict(color="#00d4aa", width=3),
            marker=dict(size=8, color="#00d4aa"),
            hovertemplate="<b>%{x|%B %Y}</b><br>Revenue: $%{y:,.2f}<extra></extra>",
        )
    )

    fig.update_layout(
        title=dict(text="Monthly Revenue Trend", x=0.5, font=dict(size=18, color="#f8fafc")),
        paper_bgcolor="#1a1c24",
        plot_bgcolor="#1a1c24",
        font=dict(color="#f8fafc"),
        xaxis=dict(
            title="Month",
            gridcolor="#334155",
            tickformat="%b %Y",
            tickangle=-45,
        ),
        yaxis=dict(
            title="Revenue ($)",
            gridcolor="#334155",
            tickprefix="$",
            tickformat=",.0f",
        ),
        hovermode="x unified",
        margin=dict(t=60, b=60, l=60, r=20),
        height=420,
    )
    return fig


def category_revenue_chart(df):
    """Revenue by product category donut chart."""
    if df.empty:
        return None

    category_stats = (
        df.groupby("category")
        .agg(revenue=("total_revenue", "sum"), orders=("order_id", "nunique"))
        .reset_index()
        .sort_values("revenue", ascending=False)
    )

    total_revenue = category_stats["revenue"].sum()
    category_stats["percentage"] = (
        category_stats["revenue"] / total_revenue * 100
    ).round(1)

    fig = go.Figure(
        data=[
            go.Pie(
                labels=category_stats["category"],
                values=category_stats["revenue"],
                hole=0.5,
                marker=dict(colors=px.colors.sequential.Tealgrn[::-1]),
                textinfo="label+percent",
                hovertemplate="<b>%{label}</b><br>Revenue: $%{value:,.2f}<br>Share: %{percent}<extra></extra>",
            )
        ]
    )

    fig.update_layout(
        title=dict(text="Revenue by Category", x=0.5, font=dict(size=18, color="#f8fafc")),
        paper_bgcolor="#1a1c24",
        plot_bgcolor="#1a1c24",
        font=dict(color="#f8fafc"),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=-0.2,
            xanchor="center",
            x=0.5,
            font=dict(color="#f8fafc"),
        ),
        margin=dict(t=60, b=60, l=20, r=20),
        height=420,
    )
    return fig


def top_products_chart(df):
    """Top 10 products by revenue bar chart."""
    if df.empty:
        return None, None

    product_stats = (
        df.groupby(["product", "category"])
        .agg(
            revenue=("total_revenue", "sum"),
            units_sold=("quantity", "sum"),
            orders=("order_id", "nunique"),
        )
        .reset_index()
        .sort_values("revenue", ascending=False)
        .head(10)
    )

    product_stats["rank"] = range(1, len(product_stats) + 1)

    fig = go.Figure(
        data=[
            go.Bar(
                x=product_stats["revenue"],
                y=product_stats["product"],
                orientation="h",
                marker=dict(color="#3a0ca3"),
                hovertemplate=(
                    "<b>%{y}</b><br>"
                    "Revenue: $%{x:,.2f}<br>"
                    "<extra></extra>"
                ),
            )
        ]
    )

    fig.update_layout(
        title=dict(text="Top 10 Products by Revenue", x=0.5, font=dict(size=18, color="#f8fafc")),
        paper_bgcolor="#1a1c24",
        plot_bgcolor="#1a1c24",
        font=dict(color="#f8fafc"),
        xaxis=dict(title="Revenue ($)", gridcolor="#334155", tickprefix="$", tickformat=",.0f"),
        yaxis=dict(title="Product", autorange="reversed"),
        margin=dict(t=60, b=40, l=120, r=40),
        height=420,
    )
    return fig, product_stats


def regional_sales_chart(df):
    """Revenue by region bar chart."""
    if df.empty:
        return None

    region_stats = (
        df.groupby("region")
        .agg(revenue=("total_revenue", "sum"), orders=("order_id", "nunique"))
        .reset_index()
        .sort_values("revenue", ascending=False)
    )

    fig = go.Figure(
        data=[
            go.Bar(
                x=region_stats["region"],
                y=region_stats["revenue"],
                marker=dict(color="#00d4aa"),
                hovertemplate=(
                    "<b>%{x}</b><br>"
                    "Revenue: $%{y:,.2f}<br>"
                    "<extra></extra>"
                ),
            )
        ]
    )

    fig.update_layout(
        title=dict(text="Revenue by Region", x=0.5, font=dict(size=18, color="#f8fafc")),
        paper_bgcolor="#1a1c24",
        plot_bgcolor="#1a1c24",
        font=dict(color="#f8fafc"),
        xaxis=dict(title="Region", gridcolor="#334155"),
        yaxis=dict(title="Revenue ($)", gridcolor="#334155", tickprefix="$", tickformat=",.0f"),
        margin=dict(t=60, b=40, l=60, r=20),
        height=420,
    )
    return fig


# ---------------------------------------------------------------------------
# Sidebar filters
# ---------------------------------------------------------------------------
def render_sidebar(df):
    """Render sidebar filters and return selected values."""
    with st.sidebar:
        st.markdown("## 📊 Filters")
        st.markdown("---")

        # Date range filter
        st.markdown("### Date Range")
        if not df.empty:
            min_date = df["order_date"].min().date()
            max_date = df["order_date"].max().date()
        else:
            min_date = date.today() - timedelta(days=180)
            max_date = date.today()

        date_range = st.date_input(
            "Select date range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
            key="date_range",
        )

        st.markdown("---")

        # Category filter
        st.markdown("### Product Category")
        all_categories = sorted(df["category"].unique()) if not df.empty else []
        selected_categories = st.multiselect(
            "Choose categories",
            options=all_categories,
            default=all_categories,
            key="category_filter",
        )

        st.markdown("---")

        # Region filter
        st.markdown("### Region")
        all_regions = sorted(df["region"].unique()) if not df.empty else []
        selected_regions = st.multiselect(
            "Choose regions",
            options=all_regions,
            default=all_regions,
            key="region_filter",
        )

        st.markdown("---")

        # Product filter
        st.markdown("### Product")
        all_products = sorted(df["product"].unique()) if not df.empty else []
        selected_products = st.multiselect(
            "Choose products",
            options=all_products,
            default=all_products,
            key="product_filter",
        )

        st.markdown("---")

        # Clear filters button
        if st.button("🗑️ Clear All Filters", use_container_width=True, key="clear_filters"):
            st.session_state.date_range = (min_date, max_date)
            st.session_state.category_filter = all_categories
            st.session_state.region_filter = all_regions
            st.session_state.product_filter = all_products
            st.rerun()

    return date_range, selected_categories, selected_regions, selected_products


# ---------------------------------------------------------------------------
# Main application
# ---------------------------------------------------------------------------
def main():
    # ------------------------------------------------------------------
    # Data source selection
    # ------------------------------------------------------------------
    st.markdown(
        '<h1 style="font-size:2rem; margin-bottom:0.5rem;">📊 Sales Analytics Dashboard</h1>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p style="color:#94a3b8; margin-bottom:2rem;">Real-time insights into revenue, orders, customers, and regional performance.</p>',
        unsafe_allow_html=True,
    )

    uploaded_file = st.file_uploader(
        "Upload your sales CSV file",
        type=["csv"],
        help="Expected columns: order_id, order_date, customer_id, product, category, quantity, unit_price, region",
    )

    # Load data
    df_raw = None
    data_source = None
    validation_error = None

    if uploaded_file is not None:
        df_raw, read_error = parse_uploaded_file(uploaded_file)
        if read_error:
            validation_error = f"Failed to read the CSV file: {read_error}"
        else:
            is_valid, missing = validate_columns(df_raw)
            if not is_valid:
                validation_error = (
                    "The uploaded file is missing required columns:\n"
                    + "\n".join(f"• {col}" for col in missing)
                    + "\n\n" + EXPECTED_SCHEMA_EXPLANATION
                )
            else:
                data_source = "upload"
    else:
        # Try sample data
        sample_df = load_sample_data()
        if sample_df is not None:
            df_raw = sample_df
            data_source = "sample"
        else:
            validation_error = "sample_sales.csv not found. Please upload a CSV file."

    # Show validation error and stop if needed
    if validation_error:
        st.error(validation_error)
        st.info("Please upload a valid CSV file or ensure sample_sales.csv exists.")
        return

    # Clean data
    df, quality_report = clean_data(df_raw)

    # Warn if substantial data was dropped
    if quality_report["original_rows"] > 0:
        dropped_pct = (
            (quality_report["original_rows"] - quality_report["final_rows"])
            / quality_report["original_rows"]
            * 100
        )
        if dropped_pct > 10:
            st.warning(
                f"⚠️ {dropped_pct:.1f}% of uploaded rows were excluded during cleaning. "
                "See the Data Quality Summary below for details."
            )

    # ------------------------------------------------------------------
    # Sidebar filters
    # ------------------------------------------------------------------
    date_range, selected_categories, selected_regions, selected_products = render_sidebar(df)

    # ------------------------------------------------------------------
    # Apply filters
    # ------------------------------------------------------------------
    filtered_df = apply_filters(df, date_range, selected_categories, selected_regions, selected_products)

    # ------------------------------------------------------------------
    # KPI Section
    # ------------------------------------------------------------------
    st.markdown('<div class="section-title">Key Performance Indicators</div>', unsafe_allow_html=True)

    col1, col2, col3, col4 = st.columns(4)

    total_revenue = filtered_df["total_revenue"].sum() if not filtered_df.empty else 0
    total_orders = filtered_df["order_id"].nunique() if not filtered_df.empty else 0
    aov = (total_revenue / total_orders) if total_orders > 0 else 0
    total_customers = filtered_df["customer_id"].nunique() if not filtered_df.empty else 0

    # Previous period comparison for revenue
    if not filtered_df.empty and len(date_range) == 2:
        current_start = pd.Timestamp(date_range[0])
        current_end = pd.Timestamp(date_range[1])
        prev_mask = get_previous_period_mask(df["order_date"], current_start, current_end)
        prev_df = df[prev_mask]

        # Apply same category/region/product filters to previous period
        if selected_categories:
            prev_df = prev_df[prev_df["category"].isin(selected_categories)]
        if selected_regions:
            prev_df = prev_df[prev_df["region"].isin(selected_regions)]
        if selected_products:
            prev_df = prev_df[prev_df["product"].isin(selected_products)]

        prev_revenue = prev_df["total_revenue"].sum() if not prev_df.empty else 0
        revenue_delta_pct = (
            ((total_revenue - prev_revenue) / prev_revenue * 100) if prev_revenue > 0 else None
        )
    else:
        revenue_delta_pct = None

    with col1:
        render_kpi("Total Revenue", total_revenue, delta_pct=revenue_delta_pct, currency=True)

    with col2:
        render_kpi("Total Orders", total_orders, currency=False)

    with col3:
        render_kpi("Average Order Value", aov, currency=True)

    with col4:
        render_kpi("Total Customers", total_customers, currency=False)

    # ------------------------------------------------------------------
    # Charts row 1: Monthly revenue + Category
    # ------------------------------------------------------------------
    st.markdown('<div class="section-title">Sales Analysis</div>', unsafe_allow_html=True)

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        fig_monthly = monthly_revenue_chart(filtered_df)
        if fig_monthly:
            st.plotly_chart(fig_monthly, use_container_width=True)
        else:
            st.info("No data available for monthly revenue chart.")

    with chart_col2:
        fig_category = category_revenue_chart(filtered_df)
        if fig_category:
            st.plotly_chart(fig_category, use_container_width=True)
        else:
            st.info("No data available for category chart.")

    # ------------------------------------------------------------------
    # Charts row 2: Top products + Regional
    # ------------------------------------------------------------------
    chart_col3, chart_col4 = st.columns(2)

    with chart_col3:
        fig_products, product_stats = top_products_chart(filtered_df)
        if fig_products:
            st.plotly_chart(fig_products, use_container_width=True)
        else:
            st.info("No data available for top products chart.")

    with chart_col4:
        fig_region = regional_sales_chart(filtered_df)
        if fig_region:
            st.plotly_chart(fig_region, use_container_width=True)
        else:
            st.info("No data available for regional chart.")

    # ------------------------------------------------------------------
    # Top 10 products table
    # ------------------------------------------------------------------
    st.markdown('<div class="section-title">Top 10 Products by Revenue</div>', unsafe_allow_html=True)

    if not filtered_df.empty and product_stats is not None:
        display_products = product_stats[["rank", "product", "category", "units_sold", "revenue"]].copy()
        display_products.columns = ["Rank", "Product", "Category", "Units Sold", "Revenue"]
        display_products["Revenue"] = display_products["Revenue"].apply(format_currency)
        st.dataframe(display_products, use_container_width=True, hide_index=True)
    else:
        st.info("No product data available.")

    # ------------------------------------------------------------------
    # Regional summary table
    # ------------------------------------------------------------------
    st.markdown('<div class="section-title">Regional Sales Summary</div>', unsafe_allow_html=True)

    if not filtered_df.empty:
        region_stats = (
            filtered_df.groupby("region")
            .agg(
                revenue=("total_revenue", "sum"),
                orders=("order_id", "nunique"),
                customers=("customer_id", "nunique"),
            )
            .reset_index()
            .sort_values("revenue", ascending=False)
        )
        region_stats["revenue"] = region_stats["revenue"].apply(format_currency)
        region_stats.columns = ["Region", "Revenue", "Orders", "Customers"]
        st.dataframe(region_stats, use_container_width=True, hide_index=True)
    else:
        st.info("No regional data available.")

    # ------------------------------------------------------------------
    # Data quality summary
    # ------------------------------------------------------------------
    st.markdown('<div class="section-title">Data Quality Summary</div>', unsafe_allow_html=True)

    qc1, qc2, qc3, qc4 = st.columns(4)
    with qc1:
        st.metric("Original Rows", quality_report["original_rows"])
    with qc2:
        st.metric("Final Rows", quality_report["final_rows"])
    with qc3:
        st.metric("Duplicates Removed", quality_report["duplicates_removed"])
    with qc4:
        st.metric("Invalid Dates Dropped", quality_report["dropped_invalid_date"])

    with st.expander("View detailed quality report"):
        quality_rows = []
        for key, val in quality_report.items():
            if key not in ["original_rows", "final_rows", "missing_by_column"]:
                quality_rows.append({"Metric": key.replace("_", " ").title(), "Value": val})
        st.dataframe(pd.DataFrame(quality_rows), use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # Filtered data preview
    # ------------------------------------------------------------------
    st.markdown('<div class="section-title">Filtered Data Preview</div>', unsafe_allow_html=True)

    if not filtered_df.empty:
        preview_cols = ["order_id", "order_date", "customer_id", "product",
                         "category", "quantity", "unit_price", "total_revenue", "region"]
        preview_df = filtered_df[preview_cols].copy()
        preview_df["order_date"] = preview_df["order_date"].dt.strftime("%Y-%m-%d")
        preview_df["unit_price"] = preview_df["unit_price"].apply(lambda x: f"${x:,.2f}")
        preview_df["total_revenue"] = preview_df["total_revenue"].apply(lambda x: f"${x:,.2f}")
        st.dataframe(preview_df.head(50), use_container_width=True, hide_index=True)
        if len(filtered_df) > 50:
            st.caption(f"Showing first 50 of {len(filtered_df)} filtered records.")
    else:
        st.info("No records match the current filter selection.")

    # ------------------------------------------------------------------
    # CSV download button
    # ------------------------------------------------------------------
    st.markdown("---")
    if not filtered_df.empty:
        csv_bytes = filtered_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Download Filtered Data (CSV)",
            data=csv_bytes,
            file_name="filtered_sales_data.csv",
            mime="text/csv",
            use_container_width=True,
        )
    else:
        st.info("No data to download. Adjust filters to include records.")

    # ------------------------------------------------------------------
    # Footer
    # ------------------------------------------------------------------
    st.markdown(
        """
        <div style="margin-top:3rem; padding-top:1rem; border-top:1px solid #334155;
                    color:#64748b; font-size:0.875rem; text-align:center;">
            Sales Analytics Dashboard &mdash; Built with Streamlit, Pandas, and Plotly
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()