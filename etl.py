"""
폴더 내 모든 '*_channel.csv' + '*_appsflyer.csv' 파일을 자동 탐색해
날짜/채널(또는 미디어소스)/캠페인/그룹/소재 기준으로 조인, 전처리 후
processed_data.csv 로 저장한다.

파일명이 늘어나도(매일 새 날짜 파일 추가) 재실행만 하면 전체를 다시 반영한다.
"""
import glob
import os
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 채널(광고 플랫폼) 표기를 appsflyer의 미디어소스 값과 맞추기 위한 매핑
CHANNEL_TO_MEDIA_SOURCE = {
    "구글": "googleadwords_int",
    "메타": "Facebook Ads",
    "네이버": "naver_search",
}

JOIN_KEYS = ["일", "채널", "캠페인", "그룹", "소재"]


def load_all(pattern: str) -> pd.DataFrame:
    files = sorted(glob.glob(os.path.join(BASE_DIR, pattern)))
    if not files:
        return pd.DataFrame()
    dfs = [pd.read_csv(f) for f in files]
    return pd.concat(dfs, ignore_index=True)


def run() -> pd.DataFrame:
    channel = load_all("*_channel.csv")
    appsflyer = load_all("*_appsflyer.csv")

    if channel.empty or appsflyer.empty:
        raise FileNotFoundError("channel 또는 appsflyer csv 파일을 찾지 못했습니다.")

    # appsflyer 쪽 미디어소스 -> 채널명(한글)으로 역매핑해서 조인 키를 통일
    media_to_channel = {v: k for k, v in CHANNEL_TO_MEDIA_SOURCE.items()}
    appsflyer = appsflyer.rename(columns={"미디어소스": "채널"})
    appsflyer["채널"] = appsflyer["채널"].map(media_to_channel).fillna(appsflyer["채널"])

    # channel과 appsflyer에 겹치는 컬럼(클릭/회원가입/구매/구매매출)이 있으므로 명시적으로 접미사 부여
    merged = channel.merge(
        appsflyer,
        on=JOIN_KEYS,
        how="outer",
        suffixes=("", "_af"),
    )

    # 지표는 channel 기준(노출/비용 보유)으로 계산, 구매 관련은 appsflyer 값을 신뢰
    merged["일"] = pd.to_datetime(merged["일"])
    merged["CTR"] = (merged["클릭"] / merged["노출"]).replace([float("inf")], 0).fillna(0)
    merged["CVR"] = (merged["구매"] / merged["클릭"]).replace([float("inf")], 0).fillna(0)
    merged["CPC"] = (merged["비용"] / merged["클릭"]).replace([float("inf")], 0).fillna(0)
    merged["ROAS"] = (merged["구매매출"] / merged["비용"]).replace([float("inf")], 0).fillna(0)

    out_path = os.path.join(BASE_DIR, "processed_data.csv")
    merged.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"저장 완료: {out_path} ({len(merged)} rows)")
    return merged


if __name__ == "__main__":
    run()
