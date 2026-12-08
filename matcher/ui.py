"""Visual building blocks: theme CSS, cards, chips and charts. All dynamic text is HTML-escaped."""
from html import escape

import altair as alt
import pandas as pd
import streamlit as st

COLORS = {"matched": "#15803d", "partial": "#b45309", "missing": "#b91c1c"}
LABELS = {"matched": "Matching", "partial": "Partial", "missing": "Missing"}

CSS = """
<style>
.block-container {padding-top: 3.5rem; max-width: 1150px;}
.hero {background: linear-gradient(120deg,#312e81,#4f46e5); color:#fff; border-radius:14px;
       padding:1.3rem 1.6rem; margin-bottom:1.2rem;}
.hero h1 {color:#fff; font-size:1.6rem; margin:0; padding:0;}
.hero p {margin:.35rem 0 0; opacity:.85;}
.cards {display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:.8rem; margin-bottom:1rem;}
.card {border:1px solid rgba(128,128,128,.25); border-radius:12px; padding:.9rem 1rem;}
.card small {opacity:.7; display:block;}
.card b {font-size:1.7rem; display:block; line-height:1.3;}
.chip {display:inline-block; border-radius:999px; padding:.2rem .7rem; margin:0 .35rem .45rem 0;
       border:1px solid; font-size:.87rem;}
</style>
"""


def setup() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def hero(title: str, subtitle: str) -> None:
    st.markdown(f'<div class="hero"><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>',
                unsafe_allow_html=True)


def cards(items: list[tuple[str, str, str]]) -> None:
    html = "".join(f'<div class="card"><small>{escape(a)}</small><b>{escape(b)}</b><small>{escape(c)}</small></div>'
                   for a, b, c in items)
    st.markdown(f'<div class="cards">{html}</div>', unsafe_allow_html=True)


def chips(names: list[str], status: str) -> None:
    if not names:
        st.caption("None")
        return
    color = COLORS[status]
    st.markdown("".join(f'<span class="chip" style="color:{color};border-color:{color}">{escape(n)}</span>'
                        for n in names), unsafe_allow_html=True)


def plain(text: str) -> None:
    """Show untrusted text without Markdown interpretation (no injected links or images)."""
    st.text(text, width="stretch")


def score_donut(score: int) -> alt.LayerChart:
    color = COLORS["matched" if score >= 75 else "partial" if score >= 50 else "missing"]
    data = pd.DataFrame({"part": ["Score", "Gap"], "value": [score, 100 - score], "order": [0, 1]})
    ring = alt.Chart(data).mark_arc(innerRadius=70, outerRadius=95).encode(
        theta="value:Q", order="order:Q", tooltip=["part", "value"],
        color=alt.Color("part:N", scale=alt.Scale(domain=["Score", "Gap"], range=[color, "#d1d5db"]), legend=None))
    label = alt.Chart(pd.DataFrame({"t": [f"{score}%"]})).mark_text(
        fontSize=34, fontWeight="bold", color=color).encode(text="t:N")
    return (ring + label).properties(height=230)


def status_chart(skills: list[dict]) -> alt.Chart:
    rows = [{"Status": LABELS[k], "Importance": imp.title(),
             "Skills": sum(s["status"] == k and s["importance"] == imp for s in skills)}
            for k in LABELS for imp in ("required", "preferred")]
    return alt.Chart(pd.DataFrame(rows)).mark_bar().encode(
        x=alt.X("Status:N", sort=list(LABELS.values()), title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("sum(Skills):Q", title="Number of skills", axis=alt.Axis(tickMinStep=1)),
        color=alt.Color("Status:N", legend=None, scale=alt.Scale(
            domain=list(LABELS.values()), range=list(COLORS.values()))),
        opacity=alt.Opacity("Importance:N", scale=alt.Scale(domain=["Required", "Preferred"], range=[1, 0.5]),
                            legend=alt.Legend(orient="bottom", title=None)),
        tooltip=["Status", "Importance", "Skills"]).properties(height=230)


def breakdown_chart(breakdown: list[dict]) -> alt.Chart:
    return alt.Chart(pd.DataFrame(breakdown)).mark_bar(color="#4f46e5", cornerRadiusEnd=4).encode(
        x=alt.X("match_pct:Q", scale=alt.Scale(domain=[0, 100]), title="Match %"),
        y=alt.Y("category:N", sort=None, title=None),
        tooltip=["category", "match_pct", "weight", "points"]).properties(height=40 * len(breakdown) + 40)
