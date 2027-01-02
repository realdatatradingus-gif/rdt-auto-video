#!/usr/bin/env python3
"""
Real Data Trading — Daily YouTube Analytics API v2 Report
Reads OAuth credentials strictly from environment variables (GitHub Secrets):
  - YT_CLIENT_ID
  - YT_CLIENT_SECRET
  - YT_REFRESH_TOKEN
Outputs:
  - analytics_latest.json (full structured data)
  - Markdown summary to $GITHUB_STEP_SUMMARY (visible directly in GitHub Actions)
"""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

OUT_DIR = Path("out_analytics")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def http_post_form(url: str, data: dict) -> dict:
    body = urlencode(data).encode("utf-8")
    req = Request(url, data=body, headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {err_body}") from exc


def http_get_json(url: str, access_token: str) -> dict:
    req = Request(url, headers={"Authorization": f"Bearer {access_token}"})
    with urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_access_token(client_id: str, client_secret: str, refresh_token: str) -> str:
    payload = http_post_form(
        "https://oauth2.googleapis.com/token",
        {
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        },
    )
    return payload["access_token"]


def fetch_channel_stats(token: str) -> dict:
    url = "https://www.googleapis.com/youtube/v3/channels?part=snippet,statistics&mine=true"
    res = http_get_json(url, token)
    items = res.get("items", [])
    if not items:
        return {}
    it = items[0]
    st = it.get("statistics", {})
    return {
        "channel_id": it.get("id"),
        "title": it.get("snippet", {}).get("title"),
        "subscribers": int(st.get("subscriberCount", 0)),
        "total_views": int(st.get("viewCount", 0)),
        "video_count": int(st.get("videoCount", 0)),
    }


def fetch_analytics_totals(token: str, start_date: str, end_date: str) -> dict:
    params = urlencode(
        {
            "ids": "channel==MINE",
            "startDate": start_date,
            "endDate": end_date,
            "metrics": "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,subscribersLost",
        }
    )
    url = f"https://youtubeanalytics.googleapis.com/v2/reports?{params}"
    res = http_get_json(url, token)
    rows = res.get("rows", [])
    if not rows:
        return {
            "views": 0,
            "watch_minutes": 0.0,
            "watch_hours": 0.0,
            "avg_view_duration_sec": 0.0,
            "avg_view_pct": 0.0,
            "subs_gained": 0,
            "subs_lost": 0,
        }
    r = rows[0]
    mins = float(r[1])
    return {
        "views": int(r[0]),
        "watch_minutes": round(mins, 1),
        "watch_hours": round(mins / 60.0, 2),
        "avg_view_duration_sec": round(float(r[2]), 1),
        "avg_view_pct": round(float(r[3]), 1),
        "subs_gained": int(r[4]),
        "subs_lost": int(r[5]),
    }


def fetch_top_videos(token: str, start_date: str, end_date: str, limit: int = 10) -> list[dict]:
    params = urlencode(
        {
            "ids": "channel==MINE",
            "startDate": start_date,
            "endDate": end_date,
            "metrics": "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained",
            "dimensions": "video",
            "sort": "-estimatedMinutesWatched",
            "maxResults": str(limit),
        }
    )
    url = f"https://youtubeanalytics.googleapis.com/v2/reports?{params}"
    res = http_get_json(url, token)
    rows = res.get("rows", [])
    if not rows:
        return []
    ids = ",".join(r[0] for r in rows)
    vmeta = http_get_json(
        f"https://www.googleapis.com/youtube/v3/videos?part=snippet,contentDetails&id={ids}",
        token,
    )
    titles = {v["id"]: v["snippet"]["title"] for v in vmeta.get("items", [])}
    out = []
    for r in rows:
        vid = r[0]
        mins = float(r[2])
        out.append(
            {
                "video_id": vid,
                "title": titles.get(vid, vid),
                "views": int(r[1]),
                "watch_hours": round(mins / 60.0, 2),
                "avd_sec": round(float(r[3]), 1),
                "avg_pct": round(float(r[4]), 1),
                "subs_gained": int(r[5]),
            }
        )
    return out


def main() -> None:
    client_id = os.environ.get("YT_CLIENT_ID", "").strip()
    client_secret = os.environ.get("YT_CLIENT_SECRET", "").strip()
    refresh_token = os.environ.get("YT_REFRESH_TOKEN", "").strip()
    if not (client_id and client_secret and refresh_token):
        raise SystemExit(
            "Missing secrets: set YT_CLIENT_ID, YT_CLIENT_SECRET, and YT_REFRESH_TOKEN in GitHub Repo Secrets."
        )

    today = dt.date.today()
    end_date = today.isoformat()
    start_7d = (today - dt.timedelta(days=7)).isoformat()
    start_28d = (today - dt.timedelta(days=28)).isoformat()

    token = get_access_token(client_id, client_secret, refresh_token)
    channel = fetch_channel_stats(token)
    d7 = fetch_analytics_totals(token, start_7d, end_date)
    d28 = fetch_analytics_totals(token, start_28d, end_date)
    top_vids = fetch_top_videos(token, start_28d, end_date, limit=10)

    report = {
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "range_7d": [start_7d, end_date],
        "range_28d": [start_28d, end_date],
        "channel": channel,
        "last_7d": d7,
        "last_28d": d28,
        "top_videos_28d": top_vids,
    }
    (OUT_DIR / "analytics_latest.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    md = [
        f"## Real Data Trading — Analytics Snapshot ({end_date})",
        "",
        f"**Channel:** {channel.get('title', 'N/A')} | **Subs:** {channel.get('subscribers', 0)} / 1,000 | **Total Views:** {channel.get('total_views', 0)} | **Videos:** {channel.get('video_count', 0)}",
        "",
        "| Window | Views | Watch Hours (Goal: 4,000) | AVD (s) | Avg % Viewed | Subs +/- |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
        f"| Last 7d | {d7['views']} | {d7['watch_hours']} | {d7['avg_view_duration_sec']} | {d7['avg_view_pct']}% | +{d7['subs_gained']} / -{d7['subs_lost']} |",
        f"| Last 28d | {d28['views']} | {d28['watch_hours']} | {d28['avg_view_duration_sec']} | {d28['avg_view_pct']}% | +{d28['subs_gained']} / -{d28['subs_lost']} |",
        "",
        "### Top Videos (Last 28d by Watch Time)",
        "| Title | Views | Watch Hours | AVD (s) | Avg % | Subs+ |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for v in top_vids:
        md.append(
            f"| [{v['title']}](https://youtu.be/{v['video_id']}) | {v['views']} | {v['watch_hours']} | {v['avd_sec']} | {v['avg_pct']}% | {v['subs_gained']} |"
        )
    summary_text = "\n".join(md) + "\n"
    print(summary_text)

    gh_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if gh_summary:
        with open(gh_summary, "a", encoding="utf-8") as fh:
            fh.write(summary_text)


if __name__ == "__main__":
    main()
