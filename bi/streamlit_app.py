"""
Metric Reconciliation & KPI Governance Platform -- Streamlit dashboard.

Five pages: Executive confidence, Definition comparison, Variance decomposition,
Record investigation, Metric governance.

All numbers come from the reconciliation outputs in data/out/ and the governance
seeds in dbt/metric_governance/seeds/. Number formatting (currency/integer/
percentage), materiality, and the open-issue list are DATA-DRIVEN (registry +
reconciliation_issues.csv) -- no values or issue text are hardcoded.

Run:  streamlit run bi/streamlit_app.py   (after `make all`)
"""
from __future__ import annotations
import os
import pandas as pd
import streamlit as st

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "data", "out")
SEEDS = os.path.join(ROOT, "dbt", "metric_governance", "seeds")

st.set_page_config(page_title="KPI Governance", layout="wide", page_icon="📊")


@st.cache_data
def load(name, folder=OUT):
    path = os.path.join(folder, name)
    return pd.read_csv(path) if os.path.exists(path) else None


def guard(df, name):
    if df is None:
        st.warning(f"`{name}` not found. Run `make all` first.")
        st.stop()
    return df


def money(x):
    x = float(x)
    return ("-$" if x < 0 else "$") + f"{abs(x):,.0f}"


def registry_fmt():
    reg = load("metric_registry.csv", SEEDS)
    fmt = {}
    if reg is not None:
        for _, r in reg.iterrows():
            fmt[r["metric_name"]] = {
                "display_type": r.get("display_type", "number"),
                "unit": r.get("unit", ""),
                "decimals": int(r.get("decimal_places", 0) or 0),
                "approved": r.get("current_approved_version", ""),
            }
    return fmt


def fmt_value(metric, val, fmt):
    if pd.isna(val):
        return "n/a"
    spec = fmt.get(metric, {})
    dt = spec.get("display_type", "number")
    if dt == "currency":
        return money(val)
    if dt == "percentage":
        return f"{val:.1%}"
    if dt == "integer":
        return f"{int(round(val)):,}"
    return f"{val:,.{spec.get('decimals', 0)}f}"


FMT = registry_fmt()
PAGES = ["1 · Executive confidence", "2 · Definition comparison",
         "3 · Variance decomposition", "4 · Record investigation", "5 · Metric governance"]
page = st.sidebar.radio("Page", PAGES)
st.sidebar.caption("Reconciliation & KPI Governance Platform")
st.sidebar.caption("Synthetic Olist-shaped data · window Apr–Jun 2026")


# ---------------------------------------------------------------- Page 1
if page == PAGES[0]:
    st.title("Executive Metric Confidence")
    versions = guard(load("metric_versions.csv"), "metric_versions.csv")
    ts = load("agreement_timeseries.csv")
    issues = load("reconciliation_issues.csv")

    st.caption("Approved KPI values, with the spread across competing definitions.")
    metrics = sorted(versions.metric.unique())
    cols = st.columns(len(metrics))
    for c, m in zip(cols, metrics):
        sub = versions[versions.metric == m]
        appr = FMT.get(m, {}).get("approved")
        arow = sub[sub.version == appr]
        aval = arow.value.iloc[0] if len(arow) else sub.value.iloc[0]
        spread = sub.value.max() - sub.value.min()
        pct = 100 * spread / aval if aval else 0
        c.metric(m.replace("_", " ").title(), fmt_value(m, aval, FMT),
                 delta=f"±{pct:.1f}% across defs", delta_color="inverse")
        c.caption(f"Approved: `{appr or 'n/a'}`")

    st.divider()
    left, right = st.columns([2, 1])
    with left:
        st.subheader("Agreement status by month")
        if ts is not None:
            show = ts[["period", "net_revenue_absolute_variance", "net_revenue_pct_variance", "agreement_status"]]
            st.dataframe(show, use_container_width=True, hide_index=True)
            st.bar_chart(ts.set_index("period")["net_revenue_pct_variance"])
    with right:
        st.subheader("Open reconciliation issues")
        if issues is not None and len(issues):
            for _, i in issues[issues.status == "OPEN"].iterrows():
                sev = str(i.get("severity", "")).lower()
                label = f"{i['metric']} · {i['period']} · {i.get('materiality_status','')}"
                if sev == "high":
                    st.error(label)
                elif sev == "medium":
                    st.warning(label)
                else:
                    st.info(label)
            st.caption("Driven by data/out/reconciliation_issues.csv — not hardcoded.")
        else:
            st.success("No open reconciliation issues.")


# ---------------------------------------------------------------- Page 2
elif page == PAGES[1]:
    st.title("Definition Comparison")
    versions = guard(load("metric_versions.csv"), "metric_versions.csv")
    ts = load("agreement_timeseries.csv")

    metric = st.selectbox("Metric", sorted(versions.metric.unique()))
    sub = versions[versions.metric == metric].sort_values("version")
    appr = FMT.get(metric, {}).get("approved")
    st.subheader(f"{metric.replace('_',' ').title()} — competing versions")
    st.caption(f"Approved canonical version: `{appr}`")
    st.bar_chart(sub.set_index("version")["value"])
    disp = sub.copy()
    disp["value"] = disp["value"].apply(lambda v: fmt_value(metric, v, FMT))
    st.dataframe(disp, use_container_width=True, hide_index=True)

    if ts is not None and metric == "net_revenue":
        st.subheader("Over time — Finance vs Exec")
        st.line_chart(ts.set_index("period")[["net_revenue_finance", "net_revenue_exec"]])
    if ts is not None and metric == "completed_orders":
        st.subheader("Over time — Ops (delivered) vs Product (created)")
        st.line_chart(ts.set_index("period")[["completed_orders_ops", "completed_orders_product"]])
    st.caption("Each version is a documented business rule (governance/contracts/).")


# ---------------------------------------------------------------- Page 3
elif page == PAGES[2]:
    st.title("Variance Decomposition — Net Revenue (Finance vs Exec)")
    var = guard(load("net_revenue_variance.csv"), "net_revenue_variance.csv")
    dec = guard(load("net_revenue_decomposition.csv"), "net_revenue_decomposition.csv")
    v = var.iloc[0]

    a, b, c = st.columns(3)
    a.metric("Finance (A)", money(v.value_a))
    b.metric("Exec (B)", money(v.value_b))
    c.metric("Signed variance", money(v.signed_variance), f"{v.percentage_variance:.2f}%", delta_color="inverse")

    dec = dec.sort_values("variance_contribution")
    dd = dec.copy()
    dd["cause"] = dd["cause"].str.replace("_", " ")
    st.subheader("Contribution of each business-rule cause")
    st.bar_chart(dd.set_index("cause")["variance_contribution"])
    st.dataframe(dd, use_container_width=True, hide_index=True)

    # plain-English explanation, generated from the data
    neg = dec[dec.variance_contribution < 0].sort_values("variance_contribution")
    pos = dec[dec.variance_contribution > 0].sort_values("variance_contribution", ascending=False)
    drivers = ", ".join(neg.cause.head(2).str.replace("_", " ")) or "none"
    offset = ", ".join(pos.cause.head(1).str.replace("_", " ")) or "none"
    st.info(
        f"Finance reported {money(abs(v.signed_variance))} "
        f"{'less' if v.signed_variance < 0 else 'more'} than the Executive dashboard. "
        f"The largest drivers were {drivers}; partially offset by {offset}."
    )
    explained = dec.variance_contribution.sum()
    pct = 100 * explained / v.signed_variance if v.signed_variance else 100
    st.success(f"Named causes sum to {money(explained)} of {money(v.signed_variance)} — "
               f"{pct:.1f}% of the variance explained.")


# ---------------------------------------------------------------- Page 4
elif page == PAGES[3]:
    st.title("Record Investigation")
    aff = guard(load("affected_records.csv"), "affected_records.csv")
    st.caption("Drill from a variance cause down to the exact orders driving it.")

    pick = st.selectbox("Filter by cause", ["(all)"] + sorted(aff.cause.unique()))
    view = aff if pick == "(all)" else aff[aff.cause == pick]

    c1, c2, c3 = st.columns(3)
    c1.metric("Orders shown", f"{view.order_id.nunique():,}")
    c2.metric("Net contribution", money(view.delta.sum()))
    c3.metric("Avg per order", money(view.delta.sum() / max(view.order_id.nunique(), 1)))
    st.dataframe(view.sort_values("delta").head(500), use_container_width=True, hide_index=True)
    st.caption("Up to 500 rows shown. Full detail in data/out/affected_records.csv.")


# ---------------------------------------------------------------- Page 5
elif page == PAGES[4]:
    st.title("Metric Governance")
    reg = load("metric_registry.csv", SEEDS)
    ver = load("metric_version.csv", SEEDS)
    own = load("metric_owner.csv", SEEDS)
    log = load("metric_change_log.csv", SEEDS)

    st.subheader("Metric registry — approved definitions")
    if reg is not None:
        st.dataframe(reg[["metric_name", "current_approved_version", "version_number",
                          "date_field", "refund_treatment", "absolute_threshold",
                          "percentage_threshold", "severity_level"]],
                     use_container_width=True, hide_index=True)

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Owners & approvers")
        if own is not None:
            st.dataframe(own, use_container_width=True, hide_index=True)
    with col2:
        st.subheader("All 15 versions")
        if ver is not None:
            st.dataframe(ver[["metric_id", "version", "is_approved"]],
                         use_container_width=True, hide_index=True)

    st.subheader("Change history")
    if log is not None:
        st.dataframe(log, use_container_width=True, hide_index=True)
    st.caption("Registry, versions, and change log are versioned dbt seeds.")
