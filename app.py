import os
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="GTA VI and Take-Two Analysis", layout="wide")

FOLDER = os.path.dirname(os.path.abspath(__file__))
RELEASES = {"GTA V": "2013-09-17", "RDR 2": "2018-10-26"}


@st.cache_data
def load_data():
    facts = pd.read_csv(os.path.join(FOLDER, "taketwo_reported_financial_facts.csv"),
                        parse_dates=["period_start", "period_end", "filed_date"])
    figures = pd.read_csv(os.path.join(FOLDER, "gta_reported_figures.csv"),
                          parse_dates=["source_date"])
    # same number repeats across filings, so keep the latest version
    facts = (facts.sort_values("filed_date")
                  .drop_duplicates(["concept", "period_start", "period_end"], keep="last")
                  .sort_values("period_end"))
    return facts, figures


facts, figures = load_data()


def get(concept):
    return facts[facts["concept"] == concept].copy()


def add_release_lines(fig):
    for game, date in RELEASES.items():
        fig.add_vline(x=date, line_dash="dash")
        fig.add_annotation(x=date, y=1, yref="paper", text=game, showarrow=False)
    return fig


# ---------- Prepare financial data ----------
income = get("NetIncomeLoss")
length = (income["period_end"] - income["period_start"]).dt.days
income = income[length.between(350, 380)].copy()          # full years only
income["Net income (USD m)"] = income["value"] / 1e6

cash = get("CashAndCashEquivalentsAtCarryingValue")
cash["Cash (USD m)"] = cash["value"] / 1e6

liab = get("ContractWithCustomerLiabilityCurrent")
liab["Customer liabilities (USD m)"] = liab["value"] / 1e6

# ---------- Page ----------
st.title("GTA VI and Take-Two Interactive: Data Analytics Project")
st.caption("Source: Take-Two's SEC filings (Kaggle dataset by johnnykhan1). "
           "Financial data runs to 30 Sep 2026, before GTA VI launched on 19 Nov 2026.")

# ---------- Question 1 ----------
st.header("Question 1: How cyclical is Take-Two's financial performance around major releases?")

rows = []
for game, date in RELEASES.items():
    d = pd.Timestamp(date)
    during = income[(income["period_start"] <= d) & (income["period_end"] >= d)]
    before = income[income["period_end"] < d].tail(1)
    if len(during) and len(before):
        b = round(before["Net income (USD m)"].iloc[0], 1)
        r = round(during["Net income (USD m)"].iloc[0], 1)
        rows.append({"Game": game, "Release date": date,
                     "Year before (USD m)": b,
                     "Release year (USD m)": r,
                     "Change (USD m)": round(r - b, 1)})
if rows:
    st.dataframe(pd.DataFrame(rows), hide_index=True)

c1, c2 = st.columns(2)
with c1:
    fig1 = px.bar(income, x="period_end", y="Net income (USD m)",
                  title="Chart 1: Annual net income (USD million)",
                  labels={"period_end": "Year end"})
    st.plotly_chart(add_release_lines(fig1), use_container_width=True)
with c2:
    fig2 = px.line(cash, x="period_end", y="Cash (USD m)",
                   title="Chart 2: Cash balance (USD million)",
                   labels={"period_end": "Date"})
    st.plotly_chart(add_release_lines(fig2), use_container_width=True)

fig3 = px.line(liab, x="period_end", y="Customer liabilities (USD m)",
               title="Chart 3: Customer liabilities / deferred revenue (USD million)",
               labels={"period_end": "Date"})
st.plotly_chart(add_release_lines(fig3), use_container_width=True)

st.info("Customer liabilities are money customers have paid that is not yet booked as revenue "
        "(for example pre-orders and virtual currency). Figures cover all of Take-Two, "
        "including Zynga's mobile games, so changes can't be blamed on console releases alone.")

# ---------- Question 2 ----------
st.header("Question 2: How does GTA VI's launch compare with GTA V's?")

day_one = (figures[(figures["metric"] == "day_one_retail_sales") &
                   figures["title"].isin(["Grand Theft Auto V", "Grand Theft Auto VI"])]
           .sort_values("source_date")
           .drop_duplicates("title", keep="last")
           .copy())
day_one["Day-one sales (USD billions)"] = day_one["value_normalized_derived"] / 1e9
day_one["Game"] = day_one["title"] + " (" + day_one["value_qualifier"].astype(str) + ")"

sales = day_one.set_index("title")["Day-one sales (USD billions)"]
if {"Grand Theft Auto V", "Grand Theft Auto VI"}.issubset(sales.index):
    m1, m2, m3 = st.columns(3)
    m1.metric("GTA V day one", f"${sales['Grand Theft Auto V']:.2f}B+")
    m2.metric("GTA VI day one", f"${sales['Grand Theft Auto VI']:.2f}B")
    m3.metric("GTA VI vs GTA V",
              f"about {sales['Grand Theft Auto VI'] / sales['Grand Theft Auto V']:.1f}x")

c3, c4 = st.columns(2)
with c3:
    fig4 = px.bar(day_one, x="Game", y="Day-one sales (USD billions)",
                  text_auto=".2f",
                  title="Chart 4: Day-one retail sales (USD billion)")
    st.plotly_chart(fig4, use_container_width=True)
with c4:
    units = figures[(figures["metric"] == "units_sold_in_cumulative") &
                    figures["title"].isin(["Grand Theft Auto V", "Grand Theft Auto series"])]
    units = units.groupby(["title", "source_date"], as_index=False)["value_normalized_derived"].max()
    units["Units sold (millions)"] = units["value_normalized_derived"] / 1e6
    fig5 = px.line(units, x="source_date", y="Units sold (millions)", color="title", markers=True,
                   title="Chart 5: Cumulative units sold, GTA V vs whole GTA series",
                   labels={"source_date": "Date reported"})
    st.plotly_chart(fig5, use_container_width=True)

st.warning("Limits: GTA V's figure is reported as 'over' an amount, so the ratio is approximate. "
           "Neither figure is adjusted for inflation. The GTA series total includes GTA V.")

with st.expander("Show the raw GTA figures"):
    st.dataframe(figures)
