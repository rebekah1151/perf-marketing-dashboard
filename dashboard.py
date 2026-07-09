"""
로컬 마케팅 성과 대시보드
실행: streamlit run dashboard.py

폴더 내 *_channel.csv / *_appsflyer.csv 를 매번 새로 스캔해 조인하므로
새 날짜 파일을 추가하고 새로고침(R)만 하면 최신 데이터가 반영된다.
"""
import streamlit as st
import pandas as pd
import plotly.express as px

from etl import run as run_etl

st.set_page_config(page_title="마케팅 성과 대시보드", layout="wide")

st.markdown(
    """
    <style>
    div[data-testid="stMetric"] {
        background-color: #f7f8fa;
        border: 1px solid #e6e6e6;
        border-radius: 16px;
        padding: 16px 18px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("📊 마케팅 성과 대시보드")
st.caption("channel + appsflyer 데이터를 날짜/채널/캠페인/그룹/소재 기준으로 조인해 시각화합니다.")


@st.cache_data
def load_data(_cache_key: str):
    return run_etl()


refresh = st.sidebar.button("🔄 폴더 재스캔(신규 파일 반영)")
cache_key = "refresh" if refresh else "default"
if refresh:
    load_data.clear()

df = load_data(cache_key)

# ── 필터 ──────────────────────────────
st.sidebar.header("필터")
date_range = st.sidebar.date_input(
    "기간",
    (df["일"].min().date(), df["일"].max().date()),
)
channels = st.sidebar.multiselect("채널", sorted(df["채널"].dropna().unique()), default=None)
campaigns = st.sidebar.multiselect("캠페인", sorted(df["캠페인"].dropna().unique()), default=None)

f = df.copy()
if isinstance(date_range, tuple) and len(date_range) == 2:
    f = f[(f["일"].dt.date >= date_range[0]) & (f["일"].dt.date <= date_range[1])]
if channels:
    f = f[f["채널"].isin(channels)]
if campaigns:
    f = f[f["캠페인"].isin(campaigns)]

# ── 핵심 지표 (KPI) ──────────────────
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("노출", f"{f['노출'].sum():,.0f}")
c2.metric("클릭", f"{f['클릭'].sum():,.0f}")
c3.metric("비용", f"₩{f['비용'].sum():,.0f}")
c4.metric("구매", f"{f['구매'].sum():,.0f}")
total_cost, total_rev = f["비용"].sum(), f["구매매출"].sum()
c5.metric("ROAS", f"{(total_rev / total_cost * 100):.0f}%" if total_cost else "-")

st.divider()

# ── 시계열 추이 ──────────────────────
st.subheader("일자별 추이")
daily = f.groupby("일")[["노출", "클릭", "비용", "구매", "구매매출"]].sum().reset_index()
metric_choice = st.selectbox("지표 선택", ["비용", "클릭", "구매", "구매매출", "노출"])
st.plotly_chart(px.line(daily, x="일", y=metric_choice, markers=True), width='stretch')

st.divider()

# ── 채널별 성과 ──────────────────────
st.subheader("채널별 성과")
by_channel = f.groupby("채널")[["노출", "클릭", "비용", "구매", "구매매출"]].sum().reset_index()
by_channel["ROAS(%)"] = (by_channel["구매매출"] / by_channel["비용"] * 100).round(0)

ch1, ch2, ch3 = st.columns(3)
with ch1:
    st.plotly_chart(
        px.bar(by_channel, x="채널", y=["비용", "구매매출"], barmode="group", title="비용 vs 구매매출"),
        width='stretch',
    )
with ch2:
    st.plotly_chart(
        px.pie(by_channel, names="채널", values="비용", title="채널별 비용 비중", hole=0.45),
        width='stretch',
    )
with ch3:
    st.plotly_chart(
        px.bar(
            by_channel.sort_values("ROAS(%)"),
            x="ROAS(%)", y="채널", orientation="h", title="채널별 ROAS",
        ),
        width='stretch',
    )

st.divider()

# ── 캠페인별 성과 ──────────────────────
st.subheader("캠페인별 성과")
by_campaign = f.groupby(["채널", "캠페인"])[["노출", "클릭", "비용", "구매", "구매매출"]].sum().reset_index()
by_campaign["ROAS(%)"] = (by_campaign["구매매출"] / by_campaign["비용"] * 100).round(0)

cp1, cp2 = st.columns(2)
with cp1:
    st.plotly_chart(
        px.bar(
            by_campaign, x="캠페인", y=["비용", "구매매출"], barmode="group", color=None,
            title="캠페인별 비용 vs 구매매출",
        ),
        width='stretch',
    )
with cp2:
    st.plotly_chart(
        px.bar(
            by_campaign.sort_values("ROAS(%)"),
            x="ROAS(%)", y="캠페인", orientation="h", color="채널", title="캠페인별 ROAS",
        ),
        width='stretch',
    )

st.divider()

# ── 소재별 성과 테이블 ──────────────
st.subheader("소재별 성과 상세")
by_creative = (
    f.groupby(["채널", "캠페인", "그룹", "소재"])[["노출", "클릭", "비용", "구매", "구매매출"]]
    .sum()
    .reset_index()
)
by_creative["CTR(%)"] = (by_creative["클릭"] / by_creative["노출"] * 100).round(2)
by_creative["CVR(%)"] = (by_creative["구매"] / by_creative["클릭"] * 100).round(2)
by_creative["ROAS(%)"] = (by_creative["구매매출"] / by_creative["비용"] * 100).round(0)
st.dataframe(by_creative.sort_values("구매매출", ascending=False), width='stretch')

st.divider()
st.subheader("원본 데이터")
st.dataframe(f, width='stretch')
