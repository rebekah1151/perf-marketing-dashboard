# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A daily performance-marketing data pipeline: raw CSV exports from an internal channel-report tool and from AppsFlyer are joined and pre-processed into a single dataset, then visualized in two dashboard variants. No package manager, no build step — plain Python scripts run directly.

## Commands

```bash
# Re-run the ETL after adding new daily CSV files to this folder
python etl.py

# Interactive dashboard (auto re-scans folder via sidebar button)
streamlit run dashboard.py

# Static dashboard (no server needed once generated — open dashboard.html directly,
# or serve it: python -m http.server 8502)
```

There is no test suite, linter, or build step in this repo.

## Data flow / architecture

```
*_channel.csv  ──┐
                 ├─▶ etl.py (run()) ─▶ processed_data.csv / processed_data.json ─▶ dashboard.py (Streamlit)
*_appsflyer.csv ─┘                                                              └▶ dashboard.html (static)
```

- **Input files**: one `channel` CSV and one `appsflyer` CSV per day, named `YYYY-MM-DD_channel.csv` / `YYYY-MM-DD_appsflyer.csv`. `etl.py` globs `*_channel.csv` and `*_appsflyer.csv` across the whole folder every run, so dropping in a new day's pair and re-running picks up the full history automatically — nothing is appended incrementally.
- **Join keys**: `일, 채널, 캠페인, 그룹, 소재` (date, channel, campaign, group, creative). Both files must match on all five for a row to merge.
- **채널 vs 미디어소스 mapping**: `channel.csv` uses Korean channel names (`구글`/`메타`/`네이버`); `appsflyer.csv` uses AppsFlyer media-source values (`googleadwords_int`/`Facebook Ads`/`naver_search`). `etl.py`'s `CHANNEL_TO_MEDIA_SOURCE` dict is the single source of truth for this mapping — extend it there when a new channel/media-source pair is added, don't hardcode the mapping elsewhere.
- **Overlapping metric columns** (클릭/회원가입/구매/구매매출 exist in both source files): the outer merge keeps `channel.csv`'s version unsuffixed and appends `_af` to AppsFlyer's version. Derived metrics (CTR/CVR/CPC/ROAS) are computed off the unsuffixed (channel-report) numbers — treat AppsFlyer's `_af` columns as the reference/reconciliation figures, not the primary metric source.
- **dashboard.py vs dashboard.html**: `dashboard.py` is the live/interactive tool (re-scans the folder on demand, filters via Streamlit widgets). `dashboard.html` is a static, self-contained snapshot — it has the processed data baked in as inline JSON (search for the JSON array in the `<script>` block) and must be regenerated whenever the underlying data changes: re-run `etl.py`, re-export to JSON, and re-inject it into the HTML (this is currently a manual 3-step process, not scripted).

## 소재(creative) naming convention (as observed in current data)

Creative filenames follow `{TYPE}_{campaign theme}_{season}_{variant}_{version}`, e.g. `VID_플러스멤버십_겨울_A_v1`:
- **Type prefix**: `VID` (video) / `IMG` (image) / `CRS` (carousel) / `TXT` (text, Naver search ads only)
- **A/B variant letter**: `_A_` / `_B_` before the version — present only when the creative is part of an A/B test; single-variant creatives omit it
- **Version suffix**: `_v1`, `_v2`, … increments when a creative is refreshed

This convention is inferred from the sample data, not an enforced schema — if you introduce new creatives, keep new type prefixes and campaign-purpose naming consistent with the existing set so `etl.py`'s join keys keep matching cleanly across the two source files (a typo in 소재 name between the channel export and the AppsFlyer export will silently drop that row from the join instead of erroring).
