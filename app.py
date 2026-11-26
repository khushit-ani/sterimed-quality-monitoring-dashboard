"""
Sterimed Medical Device Quality Monitoring
and Batch Tracking Dashboard.

Interactive quality analytics for medical-device
manufacturing using Python, SQLite, SQL and Streamlit.

Run: streamlit run app.py

NOTE: All manufacturing records are simulated.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.db import SQL_PATH, get_connection


# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Sterimed Quality Management",
    page_icon="🏥",
    layout="wide"
)


# =====================================================
# DATABASE CONNECTION
# =====================================================

@st.cache_resource
def conn():
    return get_connection()


@st.cache_data
def get_options():

    c = conn()

    def get_column(column):
        return [
            row[0]
            for row in c.execute(
                f"SELECT DISTINCT {column} "
                f"FROM inspections ORDER BY 1"
            )
        ]

    dmin, dmax = c.execute(
        "SELECT MIN(date(date)), MAX(date(date)) "
        "FROM inspections"
    ).fetchone()

    return (
        get_column("production_line"),
        get_column("product_model"),
        get_column("batch_id"),
        dmin,
        dmax
    )


# =====================================================
# SQL FILTER FUNCTIONS
# =====================================================

def build_where(date_range, lines, products):

    clauses = []
    params = []

    if isinstance(date_range, (tuple, list)):

        if len(date_range) == 2:

            clauses.append(
                "date(date) BETWEEN ? AND ?"
            )

            params.extend([
                str(date_range[0]),
                str(date_range[1])
            ])

        elif len(date_range) == 1:

            clauses.append("date(date) = ?")
            params.append(str(date_range[0]))

    elif date_range:

        clauses.append("date(date) = ?")
        params.append(str(date_range))

    if lines:

        placeholders = ",".join(
            ["?"] * len(lines)
        )

        clauses.append(
            f"production_line IN ({placeholders})"
        )

        params.extend(lines)

    if products:

        placeholders = ",".join(
            ["?"] * len(products)
        )

        clauses.append(
            f"product_model IN ({placeholders})"
        )

        params.extend(products)

    where = (
        " AND ".join(clauses)
        if clauses
        else "1=1"
    )

    return where, params


def query(sql, where, params):

    formatted_sql = sql.format(where=where)

    return pd.read_sql_query(
        formatted_sql,
        conn(),
        params=params
    )


# =====================================================
# LOAD FILTER OPTIONS
# =====================================================

(
    lines_all,
    products_all,
    batches_all,
    dmin,
    dmax
) = get_options()


# =====================================================
# SIDEBAR
# =====================================================

st.sidebar.title("🏥 Sterimed")
st.sidebar.caption("Medical Device Quality Management")

st.sidebar.divider()

st.sidebar.header("🔎 Quality Filters")

date_range = st.sidebar.date_input(
    "Manufacturing Date Range",

    value=(
        pd.to_datetime(dmin).date(),
        pd.to_datetime(dmax).date()
    ),

    min_value=pd.to_datetime(dmin).date(),

    max_value=pd.to_datetime(dmax).date()
)

lines = st.sidebar.multiselect(
    "Production Line",
    lines_all,
    default=lines_all
)

products = st.sidebar.multiselect(
    "Medical Product",
    products_all,
    default=products_all
)

where, params = build_where(
    date_range,
    lines,
    products
)

st.sidebar.divider()

st.sidebar.info(
    "This application uses simulated "
    "medical-device manufacturing data."
)


# =====================================================
# DASHBOARD HEADER
# =====================================================

st.title(
    "🏥 Medical Device Quality Monitoring"
)

st.subheader(
    "Sterimed Quality & Batch Tracking System"
)

st.caption(
    "Monitor product inspections, batch quality, "
    "manufacturing defects and rejection trends."
)

st.success(
    "Quality Analytics | Batch Traceability | "
    "Defect Monitoring | Production Analysis"
)


# =====================================================
# OVERALL QUALITY KPIs
# =====================================================

st.header("📊 Quality Overview")

kpi = query(
    """
    SELECT

        COUNT(*) AS inspected,

        SUM(
            CASE WHEN status = 'Pass'
            THEN 1 ELSE 0 END
        ) AS accepted,

        SUM(
            CASE WHEN status = 'Fail'
            THEN 1 ELSE 0 END
        ) AS rejected,

        ROUND(
            100.0 * SUM(
                CASE WHEN status = 'Fail'
                THEN 1 ELSE 0 END
            ) / NULLIF(COUNT(*), 0),
            2
        ) AS rejection_rate

    FROM inspections

    WHERE {where}
    """,
    where,
    params
).iloc[0]


c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Total Inspected",
    f"{int(kpi['inspected']):,}"
)

c2.metric(
    "Accepted Products",
    f"{int(kpi['accepted']):,}"
)

c3.metric(
    "Rejected Products",
    f"{int(kpi['rejected']):,}"
)

c4.metric(
    "Rejection Rate",
    f"{kpi['rejection_rate']:.2f}%"
    if pd.notna(kpi['rejection_rate'])
    else "0.00%"
)

st.divider()


# =====================================================
# PRODUCT-WISE QUALITY ANALYSIS
# =====================================================

st.header("🩺 Product-wise Quality Analysis")

product_data = query(
    """
    SELECT

        product_model,

        COUNT(*) AS inspected,

        SUM(
            CASE WHEN status = 'Pass'
            THEN 1 ELSE 0 END
        ) AS accepted,

        SUM(
            CASE WHEN status = 'Fail'
            THEN 1 ELSE 0 END
        ) AS rejected,

        ROUND(
            100.0 * SUM(
                CASE WHEN status = 'Fail'
                THEN 1 ELSE 0 END
            ) / COUNT(*),
            2
        ) AS rejection_rate

    FROM inspections

    WHERE {where}

    GROUP BY product_model

    ORDER BY rejection_rate DESC
    """,
    where,
    params
)

if not product_data.empty:

    left, right = st.columns(2)

    with left:

        fig = px.bar(
            product_data,
            x="product_model",
            y="rejection_rate",
            color="rejection_rate",
            color_continuous_scale="Reds",
            text="rejection_rate",
            title="Rejection Rate by Medical Product",
            labels={
                "product_model": "Medical Product",
                "rejection_rate": "Rejection Rate (%)"
            }
        )

        fig.update_traces(
            texttemplate="%{text:.2f}%",
            textposition="outside"
        )

        fig.update_layout(
            height=400,
            xaxis_tickangle=-25,
            coloraxis_showscale=False
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with right:

        fig = px.bar(
            product_data,
            x="product_model",
            y=["accepted", "rejected"],
            barmode="group",
            title="Accepted vs Rejected Products",
            labels={
                "product_model": "Medical Product",
                "value": "Quantity",
                "variable": "Inspection Result"
            },
            color_discrete_map={
                "accepted": "#2ca02c",
                "rejected": "#d62728"
            }
        )

        fig.update_layout(
            height=400,
            xaxis_tickangle=-25
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.dataframe(
        product_data,
        use_container_width=True,
        hide_index=True
    )

st.divider()


# =====================================================
# BATCH-WISE QUALITY TRACKING
# =====================================================

st.header("📦 Batch-wise Quality Tracking")

batch_data = query(
    """
    SELECT

        batch_id,

        product_model,

        production_line,

        MIN(date(date)) AS manufacturing_date,

        COUNT(*) AS total_inspected,

        SUM(
            CASE WHEN status = 'Pass'
            THEN 1 ELSE 0 END
        ) AS accepted_quantity,

        SUM(
            CASE WHEN status = 'Fail'
            THEN 1 ELSE 0 END
        ) AS rejected_quantity,

        ROUND(
            100.0 * SUM(
                CASE WHEN status = 'Fail'
                THEN 1 ELSE 0 END
            ) / COUNT(*),
            2
        ) AS rejection_rate

    FROM inspections

    WHERE {where}

    GROUP BY
        batch_id,
        product_model,
        production_line

    ORDER BY manufacturing_date DESC
    """,
    where,
    params
)

if not batch_data.empty:

    st.write(
        "Overview of manufacturing batches "
        "and their quality inspection results."
    )

    st.dataframe(
        batch_data,
        use_container_width=True,
        hide_index=True
    )

    csv_data = batch_data.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="⬇ Download Batch Report",
        data=csv_data,
        file_name="sterimed_batch_quality_report.csv",
        mime="text/csv"
    )

else:

    st.info("No batches found for the selected filters.")

st.divider()


# =====================================================
# INDIVIDUAL BATCH INSPECTION DETAILS
# =====================================================

st.header("🔍 Batch Inspection Details")

if not batch_data.empty:

    selected_batch = st.selectbox(
        "Select Batch Number",
        batch_data["batch_id"].tolist()
    )

    batch_details = pd.read_sql_query(
        """
        SELECT

            inspection_id,

            batch_id,

            date,

            product_model,

            production_line,

            status,

            defect_type,

            severity

        FROM inspections

        WHERE batch_id = ?

        ORDER BY inspection_id
        """,

        conn(),

        params=(selected_batch,)
    )

    if not batch_details.empty:

        batch_info = batch_details.iloc[0]

        st.write(
            f"**Batch ID:** {selected_batch}"
        )

        st.write(
            f"**Product:** {batch_info['product_model']}"
        )

        st.write(
            f"**Production Line:** "
            f"{batch_info['production_line']}"
        )

        total = len(batch_details)

        rejected = (
            batch_details["status"] == "Fail"
        ).sum()

        accepted = total - rejected

        rate = (
            rejected / total * 100
            if total else 0
        )

        b1, b2, b3 = st.columns(3)

        b1.metric(
            "Inspected",
            f"{total:,}"
        )

        b2.metric(
            "Accepted",
            f"{accepted:,}"
        )

        b3.metric(
            "Rejected",
            f"{rejected:,}"
        )

        st.metric(
            "Batch Rejection Rate",
            f"{rate:.2f}%"
        )

        st.dataframe(
            batch_details,
            use_container_width=True,
            hide_index=True
        )

        batch_csv = batch_details.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "⬇ Download Individual Batch Details",
            data=batch_csv,
            file_name=f"{selected_batch}_inspection_report.csv",
            mime="text/csv"
        )

st.divider()


# =====================================================
# DEFECT ANALYSIS
# =====================================================

st.header("⚠️ Manufacturing Defect Analysis")

pareto = query(
    """
    SELECT

        defect_type,

        COUNT(*) AS defect_count,

        ROUND(
            100.0 * COUNT(*) /
            SUM(COUNT(*)) OVER (),
            2
        ) AS percentage,

        ROUND(
            100.0 * SUM(COUNT(*)) OVER (
                ORDER BY COUNT(*) DESC
            ) / SUM(COUNT(*)) OVER (),
            2
        ) AS cumulative_percentage

    FROM inspections

    WHERE {where}
    AND status = 'Fail'

    GROUP BY defect_type

    ORDER BY defect_count DESC
    """,
    where,
    params
)

if not pareto.empty:

    left, right = st.columns(2)

    with left:

        fig = px.bar(
            pareto,
            x="defect_type",
            y="defect_count",
            color="defect_count",
            color_continuous_scale="Reds",
            title="Defect Distribution",
            labels={
                "defect_type": "Defect Category",
                "defect_count": "Number of Defects"
            }
        )

        fig.update_layout(
            height=400,
            xaxis_tickangle=-30,
            coloraxis_showscale=False
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with right:

        fig = go.Figure()

        fig.add_trace(
            go.Scatter(
                x=pareto["defect_type"],
                y=pareto["cumulative_percentage"],
                mode="lines+markers+text",
                text=pareto["cumulative_percentage"].astype(str) + "%",
                textposition="top center",
                name="Cumulative Defects"
            )
        )

        fig.add_hline(
            y=80,
            line_dash="dash",
            line_color="red",
            annotation_text="80% Reference"
        )

        fig.update_layout(
            title="Pareto Cumulative Defect Analysis",
            xaxis_title="Defect Category",
            yaxis_title="Cumulative Percentage",
            yaxis_range=[0, 110],
            height=400
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.subheader("Defect Summary")

    st.dataframe(
        pareto,
        use_container_width=True,
        hide_index=True
    )

st.divider()


# =====================================================
# DEFECT SEVERITY
# =====================================================

st.header("🚨 Defect Severity Analysis")

severity_data = query(
    """
    SELECT

        severity,

        COUNT(*) AS defect_count

    FROM inspections

    WHERE {where}
    AND status = 'Fail'

    GROUP BY severity

    ORDER BY
        CASE severity
            WHEN 'Critical' THEN 1
            WHEN 'Major' THEN 2
            WHEN 'Minor' THEN 3
        END
    """,
    where,
    params
)

if not severity_data.empty:

    fig = px.pie(
        severity_data,
        names="severity",
        values="defect_count",
        hole=0.5,
        title="Distribution of Defect Severity",
        color="severity",
        color_discrete_map={
            "Critical": "#d62728",
            "Major": "#ff7f0e",
            "Minor": "#2ca02c"
        }
    )

    fig.update_layout(height=400)

    st.plotly_chart(
        fig,
        use_container_width=True
    )

st.divider()


# =====================================================
# PRODUCTION LINE ANALYSIS
# =====================================================

st.header("🏭 Production Line Quality Analysis")

line_data = query(
    """
    SELECT

        production_line,

        COUNT(*) AS total_inspected,

        SUM(
            CASE WHEN status = 'Fail'
            THEN 1 ELSE 0 END
        ) AS rejected,

        ROUND(
            100.0 * SUM(
                CASE WHEN status = 'Fail'
                THEN 1 ELSE 0 END
            ) / COUNT(*),
            2
        ) AS rejection_rate

    FROM inspections

    WHERE {where}

    GROUP BY production_line

    ORDER BY rejection_rate DESC
    """,
    where,
    params
)

if not line_data.empty:

    fig = px.bar(
        line_data,
        x="production_line",
        y="rejection_rate",
        color="rejection_rate",
        text="rejection_rate",
        color_continuous_scale="Reds",
        title="Production Line Rejection Rate",
        labels={
            "production_line": "Production Line",
            "rejection_rate": "Rejection Rate (%)"
        }
    )

    fig.update_traces(
        texttemplate="%{text:.2f}%",
        textposition="outside"
    )

    fig.update_layout(
        height=400,
        coloraxis_showscale=False
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        line_data,
        use_container_width=True,
        hide_index=True
    )

st.divider()


# =====================================================
# MONTHLY QUALITY TRENDS
# =====================================================

st.header("📈 Monthly Quality Trends")

monthly_data = query(
    """
    SELECT

        strftime('%Y-%m', date) AS month,

        COUNT(*) AS total_inspected,

        SUM(
            CASE WHEN status = 'Fail'
            THEN 1 ELSE 0 END
        ) AS rejected,

        ROUND(
            100.0 * SUM(
                CASE WHEN status = 'Fail'
                THEN 1 ELSE 0 END
            ) / COUNT(*),
            2
        ) AS rejection_rate

    FROM inspections

    WHERE {where}

    GROUP BY month

    ORDER BY month
    """,
    where,
    params
)

if not monthly_data.empty:

    fig = px.line(
        monthly_data,
        x="month",
        y="rejection_rate",
        markers=True,
        title="Monthly Rejection Rate",
        labels={
            "month": "Month",
            "rejection_rate": "Rejection Rate (%)"
        }
    )

    fig.update_layout(
        height=400
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        monthly_data,
        use_container_width=True,
        hide_index=True
    )

st.divider()


# =====================================================
# SQL VIEWER
# =====================================================

with st.expander("🧮 View SQL Queries"):

    st.write(
        "The dashboard uses SQL queries "
        "to retrieve and analyse inspection records "
        "from the SQLite database."
    )

    if SQL_PATH.exists():

        st.code(
            SQL_PATH.read_text(encoding="utf-8"),
            language="sql"
        )


# =====================================================
# FOOTER
# =====================================================

st.divider()

st.caption(
    "Sterimed Medical Device Quality Monitoring System | "
    "Developed using Python, SQLite, SQL, Pandas and Streamlit."
)

st.caption(
    "Demonstration application using simulated data. "
    "Not an official Sterimed system."
)
