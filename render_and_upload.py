#!/usr/bin/env python3
"""
Real Data Trading — Multi-Scene "Viral Strategy Exposed" Backtest Engine (5–7 min Long)
- Pulls real 15-year historical daily market data via yfinance (zero lookahead: signal.shift(1))
- Rotates across 5 high-demand trading strategy myth-tests:
  Golden Cross (50/200), RSI(14) Mean Reversion, TQQQ 200-SMA Crash Filter, Gold 200-SMA, MACD Crossover
- Renders 6 dynamic animated Quant-Lab Pro scenes (1280x720, 15fps, H.264 CRF 23, AAC 128k 48kHz):
  1) Shock Hook  2) Exact Strategy Rules  3) Equity Curve Race  4) Underwater Drawdown
  5) Year-by-Year P&L Bars  6) Institutional Scorecard & Verdict
- Generates matching high-CTR 1280x720 thumbnail.png (bold typography, big $ contrast, zero avatars)
- Writes out/metadata.json for daily_video.yml -> GitHub Release -> Make.com -> YouTube Public.
"""

import asyncio
import datetime as dt
import json
import math
import os
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path("out")
OUT_DIR.mkdir(parents=True, exist_ok=True)

TOPIC_OVERRIDE = os.environ.get("TOPIC_OVERRIDE", "").strip()

DISCLAIMER = (
    "DISCLAIMER:\n"
    "YOUTUBE COPYRIGHT LAW All my videos contain content protected by the Fair Use guidelines "
    "of Section 107 of the Copyright Act. IMPORTANT: Our videos are a celebration of the creativity "
    "of our community and fans. We try to create the best and most creative images. All Ai generated "
    "images are created for entertainment and story purposes."
)

STRATEGY_ROTATION = [
    {
        "id": "golden_cross",
        "ticker": "SPY",
        "label": "S&P 500 (SPY)",
        "hero": "GOLDEN CROSS",
        "badge": "15Y REAL TEST",
        "title": "Does the Famous Golden Cross Beat Buy & Hold? (15-Year Real Test)",
        "entry": "50-day SMA crosses above 200-day SMA",
        "exit": "50-day SMA drops below 200-day SMA",
        "years": 15,
    },
    {
        "id": "rsi_mean_rev",
        "ticker": "QQQ",
        "label": "Nasdaq-100 (QQQ)",
        "hero": "RSI-14 TEST",
        "badge": "15Y REAL TEST",
        "title": "I Tested the Viral RSI Indicator on 15 Years of Nasdaq Data",
        "entry": "Buy when RSI(14) drops below 35 (oversold bounce)",
        "exit": "Exit to cash when RSI(14) climbs above 70",
        "years": 15,
    },
    {
        "id": "tqqq_sma200",
        "ticker": "TQQQ",
        "label": "3x Nasdaq (TQQQ)",
        "hero": "3X TQQQ",
        "badge": "CRASH TEST",
        "title": "TQQQ Crash Survival: Buy & Hold vs the 200-Day Escape Rule",
        "entry": "Hold TQQQ when price closes above its 200-day SMA",
        "exit": "Move to cash when price closes below its 200-day SMA",
        "years": 15,
    },
    {
        "id": "gold_sma200",
        "ticker": "GLD",
        "label": "Gold (GLD)",
        "hero": "GOLD 200-SMA",
        "badge": "15Y REAL TEST",
        "title": "The Boring Gold Strategy Tested Over 15 Years of Real Data",
        "entry": "Hold Gold (GLD) when close is above 200-day SMA",
        "exit": "Switch to cash when close falls below 200-day SMA",
        "years": 15,
    },
    {
        "id": "macd_cross",
        "ticker": "SPY",
        "label": "S&P 500 (SPY)",
        "hero": "MACD MYTH",
        "badge": "15Y REAL TEST",
        "title": "Why Most Traders Lose With the Classic MACD Crossover",
        "entry": "MACD (12,26) line above 9-day Signal line",
        "exit": "MACD line drops below 9-day Signal line",
        "years": 15,
    },
]

VOICES = [
    ("en-US-AndrewNeural", "RoundA_Male"),
    ("en-US-AvaNeural", "RoundB_Female"),
]

W, H, FPS = 1280, 720, 15
BG = (7, 11, 20)
PANEL = (13, 20, 34)
GRID = (26, 37, 58)
CYAN = (0, 229, 255)
GREEN = (0, 230, 118)
RED = (255, 82, 82)
GOLD = (255, 196, 61)
WHITE = (240, 245, 252)
MUTED = (140, 155, 180)


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def compute_rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0.0).ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    loss = (-delta.clip(upper=0.0)).ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    rs = gain / loss.replace(0.0, np.nan)
    return 100.0 - (100.0 / (1.0 + rs))


def compute_signal(strat_id: str, close: pd.Series) -> pd.Series:
    if strat_id == "golden_cross":
        sma50 = close.rolling(50).mean()
        sma200 = close.rolling(200).mean()
        raw = (sma50 > sma200).astype(float)
    elif strat_id == "rsi_mean_rev":
        rsi = compute_rsi(close, 14)
        pos = np.zeros(len(close), dtype=float)
        in_pos = 0.0
        for i, val in enumerate(rsi.values):
            if np.isnan(val):
                pos[i] = 0.0
                continue
            if in_pos == 0.0 and val < 35.0:
                in_pos = 1.0
            elif in_pos == 1.0 and val > 70.0:
                in_pos = 0.0
            pos[i] = in_pos
        raw = pd.Series(pos, index=close.index)
    elif strat_id == "macd_cross":
        ema12 = close.ewm(span=12, adjust=False).mean()
        ema26 = close.ewm(span=26, adjust=False).mean()
        macd = ema12 - ema26
        sig_line = macd.ewm(span=9, adjust=False).mean()
        raw = (macd > sig_line).astype(float)
    else:
        sma200 = close.rolling(200).mean()
        raw = (close > sma200).astype(float)
    return raw.shift(1).fillna(0.0)


def fetch_backtest(cfg: dict) -> dict:
    end = dt.date.today()
    start = end - dt.timedelta(days=365 * cfg["years"])
    df = yf.download(cfg["ticker"], start=str(start), end=str(end), progress=False, auto_adjust=True)
    if df.empty or len(df) < 400:
        raise RuntimeError(f"Insufficient market data returned for {cfg['ticker']}")
    close = df["Close"]
    if isinstance(close, pd.DataFrame):
        close = close.iloc[:, 0]
    close = close.dropna()
    rets = close.pct_change().fillna(0.0)
    sig = compute_signal(cfg["id"], close)

    bh_rets = rets
    st_rets = rets * sig
    bh_eq = (1.0 + bh_rets).cumprod()
    st_eq = (1.0 + st_rets).cumprod()
    n_years = max(1.0, len(close) / 252.0)

    def stats(eq: pd.Series, r: pd.Series) -> dict:
        final = float(eq.iloc[-1])
        cagr = (final ** (1.0 / n_years) - 1.0) * 100.0
        dd_series = ((eq / eq.cummax()) - 1.0) * 100.0
        max_dd = float(dd_series.min())
        vol = float(r.std() * np.sqrt(252.0))
        sharpe = float((r.mean() * 252.0) / vol) if vol > 1e-9 else 0.0
        return {
            "final": round(final * 10000),
            "cagr": round(cagr, 1),
            "dd": round(max_dd, 1),
            "sharpe": round(sharpe, 2),
            "dd_series": dd_series,
        }

    bh_s = stats(bh_eq, bh_rets)
    st_s = stats(st_eq, st_rets)

    bh_yr = (1.0 + bh_rets).groupby(bh_rets.index.year).prod() - 1.0
    st_yr = (1.0 + st_rets).groupby(st_rets.index.year).prod() - 1.0
    years_list = sorted(set(bh_yr.index).intersection(set(st_yr.index)))[-12:]
    annual_bh = [round(float(bh_yr.loc[y]) * 100.0, 1) for y in years_list]
    annual_st = [round(float(st_yr.loc[y]) * 100.0, 1) for y in years_list]
    win_years = sum(1 for a, b in zip(annual_st, annual_bh) if a >= b)

    switches = int((sig.diff().abs() > 0).sum())
    time_in = round(float(sig.mean() * 100.0), 1)
    worst_yr_idx = int(np.argmin(annual_bh))
    best_yr_idx = int(np.argmax(annual_bh))

    idx = np.linspace(0, len(close) - 1, 180).astype(int)
    return {
        "ticker": cfg["ticker"],
        "label": cfg["label"],
        "hero": cfg["hero"],
        "badge": cfg["badge"],
        "entry": cfg["entry"],
        "exit": cfg["exit"],
        "years": round(n_years, 1),
        "bh_final": bh_s["final"],
        "bh_cagr": bh_s["cagr"],
        "bh_dd": bh_s["dd"],
        "bh_sharpe": bh_s["sharpe"],
        "st_final": st_s["final"],
        "st_cagr": st_s["cagr"],
        "st_dd": st_s["dd"],
        "st_sharpe": st_s["sharpe"],
        "switches": switches,
        "time_in": time_in,
        "win_years": win_years,
        "total_years_shown": len(years_list),
        "years_labels": [str(y) for y in years_list],
        "annual_bh": annual_bh,
        "annual_st": annual_st,
        "worst_year": str(years_list[worst_yr_idx]),
        "worst_bh": annual_bh[worst_yr_idx],
        "worst_st": annual_st[worst_yr_idx],
        "best_year": str(years_list[best_yr_idx]),
        "best_bh": annual_bh[best_yr_idx],
        "best_st": annual_st[best_yr_idx],
        "bh_curve": [float(bh_eq.iloc[i]) * 10000 for i in idx],
        "st_curve": [float(st_eq.iloc[i]) * 10000 for i in idx],
        "bh_dd_curve": [float(bh_s["dd_series"].iloc[i]) for i in idx],
        "st_dd_curve": [float(st_s["dd_series"].iloc[i]) for i in idx],
    }


def build_script(data: dict) -> str:
    better_ret = "Buy and Hold" if data["bh_final"] >= data["st_final"] else f"the {data['hero']} rule"
    dd_diff = round(abs(data["bh_dd"]) - abs(data["st_dd"]), 1)
    dd_line = (
        f"It cut the worst drawdown by {dd_diff} percentage points."
        if dd_diff > 0
        else f"Surprisingly, it did not shrink the worst drawdown — losing {abs(dd_diff)} percentage points worse."
    )
    dollar_gap = abs(data["bh_final"] - data["st_final"])
    return (
        f"Here is a blunt reality check on {data['hero']} using {data['years']} years of real {data['label']} close prices. "
        f"Most trading videos show you one lucky winning streak and hide the rest. "
        f"We ran the exact rule across every single trading day with zero hindsight bias. "
        f"Before looking at the chart, remember the headline shock: ten thousand dollars in simple Buy and Hold "
        f"finished at {data['bh_final']:,} dollars. The {data['hero']} rule finished at {data['st_final']:,} dollars — "
        f"a gap of {dollar_gap:,} dollars. {dd_line} "
        f"This video is for educational and research purposes only, never financial advice. "
        f"Let's lock down the exact rules so there is zero ambiguity. "
        f"Entry rule: {data['entry']}. "
        f"Exit rule: {data['exit']}. "
        f"Execution uses the next day's return — meaning zero lookahead cheating, no cherry-picking, "
        f"and full exposure to every crash, whipsaw, and boring sideways stretch over {data['years']} years. "
        f"Now watch the full equity curve race starting with ten thousand dollars. "
        f"Simple Buy and Hold compounded at {data['bh_cagr']} percent per year with a Sharpe ratio of {data['bh_sharpe']}. "
        f"The strategy spent {data['time_in']} percent of all trading days invested in the market, "
        f"switching in and out {data['switches']} times total. "
        f"Every time you flip back to cash, you dodge potential pain — but you also risk missing the sharpest "
        f"V-shaped rebounds that drive a huge share of long-term equity gains. "
        f"Over the full period, {data['hero']} compounded at {data['st_cagr']} percent per year, "
        f"with a Sharpe ratio of {data['st_sharpe']}. "
        f"Now look at the chart most gurus conveniently delete: the underwater drawdown chart. "
        f"Returns feel great on a screenshot, but drawdown decides whether a real human actually survives a strategy. "
        f"Buy and Hold forced investors to sit through a brutal maximum drop of {data['bh_dd']} percent from peak to trough. "
        f"Compare that against the rule's worst peak-to-trough drop of {data['st_dd']} percent. "
        f"Imagine checking your account month after month during the worst selloff. "
        f"For most retail traders, emotional capitulation happens near the bottom, not the top. "
        f"Now let's break it down year by year across the last {data['total_years_shown']} calendar years. "
        f"The strategy beat or matched Buy and Hold in {data['win_years']} out of {data['total_years_shown']} years. "
        f"Look closely at the two extremes. "
        f"The worst calendar year for Buy and Hold was {data['worst_year']}, dropping {data['worst_bh']} percent, "
        f"while the rule finished that same year at {data['worst_st']} percent. "
        f"On the flip side, the strongest year was {data['best_year']}, where Buy and Hold surged {data['best_bh']} percent, "
        f"versus {data['best_st']} percent for the rule. "
        f"That single contrast exposes the real tradeoff: rules designed to dodge crashes almost always lag "
        f"during explosive melt-ups, and frequent signals add taxes and slippage you must subtract in real trading. "
        f"So here is the final institutional scorecard on {data['label']}. "
        f"Winner on raw ending dollars: {better_ret}. "
        f"Buy and Hold delivered {data['bh_final']:,} dollars, {data['bh_cagr']} percent CAGR, "
        f"{data['bh_dd']} percent max drawdown, and a {data['bh_sharpe']} Sharpe ratio. "
        f"The {data['hero']} rule delivered {data['st_final']:,} dollars, {data['st_cagr']} percent CAGR, "
        f"{data['st_dd']} percent max drawdown, and a {data['st_sharpe']} Sharpe ratio across {data['switches']} switches. "
        f"Bottom line: no popular indicator is magic. Before trusting any strategy from social media, "
        f"test it over full bull and bear cycles and judge it by both return and drawdown survival. "
        f"If you want more viral trading strategies exposed on real historical data, subscribe to Real Data Trading."
    )


def build_description(data: dict) -> str:
    return (
        f"We tested {data['hero']} on {data['years']} years of real {data['label']} ({data['ticker']}) "
        f"historical data with strict zero-lookahead execution.\n\n"
        f"Exact Rules:\n"
        f"• Entry: {data['entry']}\n"
        f"• Exit: {data['exit']}\n"
        f"• Execution: Signal on close applies to next day return (no hindsight bias)\n\n"
        f"Full Results ($10,000 Starting Capital):\n"
        f"• Buy & Hold: ${data['bh_final']:,} | CAGR {data['bh_cagr']}% | Max DD {data['bh_dd']}% | Sharpe {data['bh_sharpe']}\n"
        f"• {data['hero']}: ${data['st_final']:,} | CAGR {data['st_cagr']}% | Max DD {data['st_dd']}% | Sharpe {data['st_sharpe']}\n"
        f"• Time in Market: {data['time_in']}% | Total Switches: {data['switches']} | Beat/Tie Years: {data['win_years']}/{data['total_years_shown']}\n"
        f"• Worst Year ({data['worst_year']}): BH {data['worst_bh']}% vs Rule {data['worst_st']}%\n"
        f"• Best Year ({data['best_year']}): BH {data['best_bh']}% vs Rule {data['best_st']}%\n\n"
        f"Data source: Yahoo Finance ({data['ticker']}). Educational backtest only — not financial advice.\n\n"
        f"{DISCLAIMER}"
    )


def render_thumbnail(data: dict, out_png: Path) -> None:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for gx in range(0, W, 64):
        d.line([(gx, 0), (gx, H)], fill=(15, 22, 36), width=1)
    for gy in range(0, H, 64):
        d.line([(0, gy), (W, gy)], fill=(15, 22, 36), width=1)

    d.rectangle([0, 0, 14, H], fill=RED if data["st_final"] < data["bh_final"] else GREEN)

    d.rounded_rectangle([W - 315, 42, W - 44, 110], radius=34, fill=PANEL, outline=CYAN, width=3)
    d.text((W - 284, 58), data["badge"], fill=CYAN, font=load_font(28, True))

    d.text((64, 48), data["hero"], fill=WHITE, font=load_font(94, True))
    verdict_txt = "LOST TO BUY & HOLD" if data["st_final"] < data["bh_final"] else "BEAT BUY & HOLD"
    verdict_col = RED if data["st_final"] < data["bh_final"] else GREEN
    d.text((68, 166), verdict_txt, fill=verdict_col, font=load_font(54, True))

    d.rounded_rectangle([64, 260, 410, 384], radius=16, fill=PANEL, outline=CYAN, width=3)
    d.text((88, 276), "BUY & HOLD ($10K)", fill=CYAN, font=load_font(22, True))
    d.text((88, 310), f"${data['bh_final']:,}", fill=WHITE, font=load_font(50, True))

    d.rounded_rectangle([432, 260, 778, 384], radius=16, fill=PANEL, outline=verdict_col, width=3)
    d.text((456, 276), f"{data['hero']} ($10K)", fill=verdict_col, font=load_font(22, True))
    d.text((456, 310), f"${data['st_final']:,}", fill=WHITE, font=load_font(50, True))

    d.rounded_rectangle([800, 260, W - 48, 384], radius=16, fill=PANEL, outline=GOLD, width=3)
    d.text((824, 276), "WORST CRASH", fill=GOLD, font=load_font(22, True))
    d.text((824, 310), f"{data['bh_dd']}%", fill=RED, font=load_font(50, True))

    bh, st = data["bh_curve"], data["st_curve"]
    max_val = max(max(bh), max(st)) * 1.08
    min_val = min(min(bh), min(st)) * 0.92
    x0, y0, cw, ch = 64, 424, W - 128, 248

    def map_pt(i: int, val: float) -> tuple[float, float]:
        x = x0 + (i / (len(bh) - 1)) * cw
        y = y0 + ch - ((val - min_val) / max(1.0, (max_val - min_val))) * ch
        return x, y

    bh_pts = [map_pt(i, bh[i]) for i in range(len(bh))]
    st_pts = [map_pt(i, st[i]) for i in range(len(st))]
    d.line(bh_pts, fill=(0, 120, 160), width=14)
    d.line(bh_pts, fill=CYAN, width=6)
    d.line(st_pts, fill=(0, 130, 65), width=14)
    d.line(st_pts, fill=GREEN, width=6)
    img.save(str(out_png), format="PNG", optimize=True)


async def synth_tts(text: str, voice: str, out_mp3: Path) -> None:
    import edge_tts

    comm = edge_tts.Communicate(text=text, voice=voice, rate="+2%")
    await comm.save(str(out_mp3))


def get_duration(media_path: Path) -> float:
    return float(
        subprocess.check_output(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(media_path),
            ],
            text=True,
        ).strip()
    )


def draw_chrome(d: ImageDraw.ImageDraw, t: float, prog: float, chapter: str, data: dict, fonts: dict) -> None:
    offset = int(t * 18) % 64
    for gx in range(-64, W + 64, 64):
        d.line([(gx + offset, 0), (gx + offset, H)], fill=(14, 20, 34), width=1)
    for gy in range(0, H, 64):
        d.line([(0, gy), (W, gy)], fill=(14, 20, 34), width=1)
    d.rounded_rectangle([36, 22, W - 36, 98], radius=14, fill=PANEL, outline=GRID, width=2)
    d.text((60, 36), f"REAL DATA TRADING  •  {data['label'].upper()}  •  {chapter}", fill=CYAN, font=fonts["tag"])
    d.text((W - 240, 36), f"{int(prog * 100):02d}% COMPLETE", fill=GOLD, font=fonts["tag"])
    d.rectangle([36, H - 28, W - 36, H - 18], fill=GRID)
    d.rectangle([36, H - 28, 36 + int((W - 72) * prog), H - 18], fill=CYAN)
    d.text((36, H - 54), f"Zero-Lookahead Backtest  •  Yahoo Finance ({data['ticker']})  •  Educational Only", fill=MUTED, font=fonts["sm"])


def render_video(data: dict, audio_path: Path, out_mp4: Path) -> None:
    duration = get_duration(audio_path)
    total_frames = max(1, int(math.ceil(duration * FPS)))
    fonts = {
        "tag": load_font(22, True),
        "sm": load_font(20, False),
        "sub": load_font(26, False),
        "h1": load_font(62, True),
        "h2": load_font(42, True),
        "big": load_font(54, True),
        "card_lbl": load_font(22, True),
    }

    bh, st = data["bh_curve"], data["st_curve"]
    max_eq, min_eq = max(max(bh), max(st)) * 1.12, min(min(bh), min(st)) * 0.90
    bh_dd, st_dd = data["bh_dd_curve"], data["st_dd_curve"]
    min_dd = min(min(bh_dd), min(st_dd), -5.0) * 1.12

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(audio_path),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-ar", "48000",
        "-shortest", "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for frame_idx in range(total_frames):
            t = frame_idx / FPS
            prog = t / max(0.1, duration)
            img = Image.new("RGB", (W, H), BG)
            d = ImageDraw.Draw(img)

            if prog < 0.12:
                sp = prog / 0.12
                draw_chrome(d, t, prog, "REALITY CHECK", data, fonts)
                d.text((64, 134), f"{data['hero']} — {data['years']}Y VERDICT", fill=GOLD, font=fonts["h2"])
                d.rounded_rectangle([64, 214, 616, 480], radius=22, fill=PANEL, outline=CYAN, width=3)
                d.text((98, 250), "BUY & HOLD ($10K)", fill=CYAN, font=fonts["card_lbl"])
                d.text((98, 300), f"${int(10000 + (data['bh_final'] - 10000) * min(1.0, sp * 1.4)):,}", fill=WHITE, font=fonts["h1"])
                d.text((98, 396), f"CAGR: {data['bh_cagr']}%   |   Max DD: {data['bh_dd']}%", fill=RED, font=fonts["sub"])

                col = GREEN if data["st_final"] >= data["bh_final"] else RED
                d.rounded_rectangle([664, 214, W - 64, 480], radius=22, fill=PANEL, outline=col, width=3)
                d.text((698, 250), f"{data['hero']} ($10K)", fill=col, font=fonts["card_lbl"])
                d.text((698, 300), f"${int(10000 + (data['st_final'] - 10000) * min(1.0, sp * 1.4)):,}", fill=WHITE, font=fonts["h1"])
                d.text((698, 396), f"CAGR: {data['st_cagr']}%   |   Max DD: {data['st_dd']}%", fill=GOLD, font=fonts["sub"])

                gap = abs(data["bh_final"] - data["st_final"])
                d.rounded_rectangle([64, 514, W - 64, 622], radius=16, fill=(22, 16, 26), outline=GOLD, width=2)
                d.text((98, 548), f"DOLLAR GAP: ${gap:,}   •   {data['switches']} TOTAL SWITCHES   •   {data['time_in']}% INVESTED", fill=WHITE, font=fonts["sub"])

            elif prog < 0.25:
                draw_chrome(d, t, prog, "EXACT RULES (NO CHEATING)", data, fonts)
                cards = [
                    ("1. ENTRY RULE", data["entry"], GREEN, 134),
                    ("2. EXIT RULE", data["exit"], RED, 308),
                    ("3. ZERO-LOOKAHEAD EXECUTION", "Signal computed at close → applied to next day's return (shift 1). Zero hindsight.", CYAN, 482),
                ]
                for heading, body, col, y0 in cards:
                    d.rounded_rectangle([64, y0, W - 64, y0 + 144], radius=18, fill=PANEL, outline=col, width=3)
                    d.text((98, y0 + 24), heading, fill=col, font=fonts["card_lbl"])
                    d.text((98, y0 + 68), body[:76], fill=WHITE, font=fonts["sub"])

            elif prog < 0.52:
                sp = (prog - 0.25) / 0.27
                draw_chrome(d, t, prog, "15Y EQUITY CURVE RACE", data, fonts)
                cx0, cy0, cw, ch = 56, 132, 810, 504
                d.rounded_rectangle([36, 118, 888, 650], radius=18, fill=PANEL, outline=GRID, width=2)
                for k in range(5):
                    gy = cy0 + int(ch * k / 4)
                    d.line([(cx0, gy), (cx0 + cw, gy)], fill=GRID, width=1)
                dn = max(2, int(min(1.0, sp * 1.1) * len(bh)))
                bh_pts = [(cx0 + (i / (len(bh) - 1)) * cw, cy0 + ch - ((bh[i] - min_eq) / max(1.0, max_eq - min_eq)) * (ch - 30) - 10) for i in range(dn)]
                st_pts = [(cx0 + (i / (len(st) - 1)) * cw, cy0 + ch - ((st[i] - min_eq) / max(1.0, max_eq - min_eq)) * (ch - 30) - 10) for i in range(dn)]
                d.line(bh_pts, fill=CYAN, width=4)
                d.line(st_pts, fill=GREEN, width=4)
                d.ellipse([bh_pts[-1][0] - 7, bh_pts[-1][1] - 7, bh_pts[-1][0] + 7, bh_pts[-1][1] + 7], fill=CYAN)
                d.ellipse([st_pts[-1][0] - 7, st_pts[-1][1] - 7, st_pts[-1][0] + 7, st_pts[-1][1] + 7], fill=GREEN)
                d.text((cx0 + 10, cy0 - 2), "■ Buy & Hold", fill=CYAN, font=fonts["sm"])
                d.text((cx0 + 180, cy0 - 2), f"■ {data['hero']}", fill=GREEN, font=fonts["sm"])

                d.rounded_rectangle([910, 118, W - 36, 374], radius=18, fill=PANEL, outline=CYAN, width=2)
                d.text((936, 144), "BUY & HOLD", fill=CYAN, font=fonts["card_lbl"])
                d.text((936, 186), f"${int(bh[dn - 1]):,}", fill=WHITE, font=fonts["big"])
                d.text((936, 266), f"CAGR: {data['bh_cagr']}%", fill=GREEN if data["bh_cagr"] >= 0 else RED, font=fonts["sub"])
                d.text((936, 308), f"Sharpe: {data['bh_sharpe']}", fill=GOLD, font=fonts["sub"])

                d.rounded_rectangle([910, 394, W - 36, 650], radius=18, fill=PANEL, outline=GREEN, width=2)
                d.text((936, 420), data["hero"], fill=GREEN, font=fonts["card_lbl"])
                d.text((936, 462), f"${int(st[dn - 1]):,}", fill=WHITE, font=fonts["big"])
                d.text((936, 542), f"CAGR: {data['st_cagr']}%", fill=GREEN if data["st_cagr"] >= 0 else RED, font=fonts["sub"])
                d.text((936, 584), f"Sharpe: {data['st_sharpe']}", fill=GOLD, font=fonts["sub"])

            elif prog < 0.70:
                sp = (prog - 0.52) / 0.18
                draw_chrome(d, t, prog, "UNDERWATER DRAWDOWN (PAIN)", data, fonts)
                cx0, cy0, cw, ch = 56, 140, W - 112, 420
                d.rounded_rectangle([36, 118, W - 36, 650], radius=18, fill=PANEL, outline=RED, width=2)
                d.line([(cx0, cy0), (cx0 + cw, cy0)], fill=WHITE, width=2)
                for k in range(1, 5):
                    gy = cy0 + int(ch * k / 4)
                    d.line([(cx0, gy), (cx0 + cw, gy)], fill=GRID, width=1)
                    d.text((cx0 + 6, gy - 22), f"{round(min_dd * k / 4, 0):.0f}%", fill=MUTED, font=fonts["sm"])
                dn = max(2, int(min(1.0, sp * 1.15) * len(bh_dd)))
                b_pts = [(cx0 + (i / (len(bh_dd) - 1)) * cw, cy0 + (bh_dd[i] / min_dd) * ch) for i in range(dn)]
                s_pts = [(cx0 + (i / (len(st_dd) - 1)) * cw, cy0 + (st_dd[i] / min_dd) * ch) for i in range(dn)]
                d.line(b_pts, fill=RED, width=4)
                d.line(s_pts, fill=GREEN, width=4)
                d.text((cx0 + 18, 590), f"■ Buy & Hold Max Crash: {data['bh_dd']}%", fill=RED, font=fonts["sub"])
                d.text((cx0 + 540, 590), f"■ {data['hero']} Max Crash: {data['st_dd']}%", fill=GREEN, font=fonts["sub"])

            elif prog < 0.88:
                sp = (prog - 0.70) / 0.18
                draw_chrome(d, t, prog, "YEAR-BY-YEAR P&L BREAKDOWN", data, fonts)
                d.rounded_rectangle([36, 118, W - 36, 650], radius=18, fill=PANEL, outline=GRID, width=2)
                yrs = data["years_labels"]
                ab, ast = data["annual_bh"], data["annual_st"]
                n = len(yrs)
                max_abs = max(max(abs(v) for v in ab), max(abs(v) for v in ast), 10.0) * 1.15
                mid_y = 395
                bar_h_max = 200
                d.line([(68, mid_y), (W - 68, mid_y)], fill=WHITE, width=2)
                slot_w = (W - 140) / max(1, n)
                shown = max(1, int(math.ceil(min(1.0, sp * 1.2) * n)))
                for i in range(shown):
                    bx = 76 + i * slot_w
                    bw = max(8, int(slot_w * 0.34))
                    bh_px = int((ab[i] / max_abs) * bar_h_max)
                    st_px = int((ast[i] / max_abs) * bar_h_max)
                    y_top, y_bot = (mid_y - bh_px, mid_y) if bh_px >= 0 else (mid_y, mid_y - bh_px)
                    d.rectangle([bx, y_top, bx + bw, y_bot], fill=CYAN)
                    y_top2, y_bot2 = (mid_y - st_px, mid_y) if st_px >= 0 else (mid_y, mid_y - st_px)
                    d.rectangle([bx + bw + 3, y_top2, bx + 2 * bw + 3, y_bot2], fill=GREEN if ast[i] >= 0 else RED)
                    d.text((bx, 608), yrs[i][2:], fill=MUTED, font=fonts["sm"])
                d.text((76, 138), f"■ Buy & Hold    ■ {data['hero']} (green+/red-)    |    Won/Tied: {data['win_years']}/{n} Years", fill=WHITE, font=fonts["sm"])

            else:
                draw_chrome(d, t, prog, "FINAL SCORECARD & VERDICT", data, fonts)
                rows = [
                    ("Ending Value ($10K)", f"${data['bh_final']:,}", f"${data['st_final']:,}"),
                    ("Annual CAGR", f"{data['bh_cagr']}%", f"{data['st_cagr']}%"),
                    ("Max Drawdown", f"{data['bh_dd']}%", f"{data['st_dd']}%"),
                    ("Sharpe Ratio", f"{data['bh_sharpe']}", f"{data['st_sharpe']}"),
                    ("Time in Market", "100.0%", f"{data['time_in']}%"),
                    ("Total Switches", "0", f"{data['switches']}"),
                ]
                d.rounded_rectangle([64, 128, W - 64, 540], radius=18, fill=PANEL, outline=GRID, width=2)
                d.text((108, 152), "METRIC", fill=GOLD, font=fonts["card_lbl"])
                d.text((540, 152), "BUY & HOLD", fill=CYAN, font=fonts["card_lbl"])
                d.text((870, 152), data["hero"], fill=GREEN, font=fonts["card_lbl"])
                for idx_r, (k_txt, b_txt, s_txt) in enumerate(rows):
                    ry = 204 + idx_r * 54
                    d.line([(96, ry - 8), (W - 96, ry - 8)], fill=GRID, width=1)
                    d.text((108, ry), k_txt, fill=WHITE, font=fonts["sub"])
                    d.text((540, ry), b_txt, fill=CYAN, font=fonts["sub"])
                    d.text((870, ry), s_txt, fill=GREEN, font=fonts["sub"])
                winner = "BUY & HOLD" if data["bh_final"] >= data["st_final"] else data["hero"]
                d.rounded_rectangle([64, 560, W - 64, 646], radius=16, fill=(14, 28, 22), outline=GOLD, width=2)
                d.text((98, 588), f"DOLLAR WINNER: {winner}   •   SUBSCRIBE FOR DAILY REAL DATA TESTS", fill=GOLD, font=fonts["sub"])

            proc.stdin.write(img.tobytes())
    finally:
        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg failed with exit code {ret}")


def main() -> None:
    day_num = dt.date.today().toordinal()
    cfg = STRATEGY_ROTATION[day_num % len(STRATEGY_ROTATION)]
    title = TOPIC_OVERRIDE if TOPIC_OVERRIDE else cfg["title"]
    voice, voice_tag = VOICES[day_num % len(VOICES)]

    print(f"[1/5] Fetching 15Y data: {cfg['ticker']} ({cfg['id']}) | Voice: {voice}")
    data = fetch_backtest(cfg)
    print(f"      BH=${data['bh_final']:,} ({data['bh_cagr']}%) | {data['hero']}=${data['st_final']:,} ({data['st_cagr']}%)")

    script = build_script(data)
    audio_path = OUT_DIR / "voice.mp3"
    print(f"[2/5] Synthesizing multi-scene voiceover ({len(script.split())} words)...")
    asyncio.run(synth_tts(script, voice, audio_path))

    safe_title = "".join(ch for ch in title if ch.isalnum() or ch in (" ", "-", "_")).strip()
    mp4_path = OUT_DIR / f"{safe_title}.mp4"
    thumb_path = OUT_DIR / "thumbnail.png"

    print(f"[3/5] Rendering 6-scene Quant-Lab Pro MP4 -> {mp4_path.name}")
    render_video(data, audio_path, mp4_path)
    print(f"      Rendered {mp4_path.stat().st_size / (1024 * 1024):.2f} MB OK")

    print(f"[4/5] Rendering high-CTR thumbnail -> {thumb_path.name}")
    render_thumbnail(data, thumb_path)

    meta = {
        "title": title,
        "description": build_description(data),
        "filename": mp4_path.name,
        "mp4_path": str(mp4_path),
        "thumb_path": str(thumb_path),
        "thumb_filename": thumb_path.name,
        "ticker": cfg["ticker"],
        "strategy_id": cfg["id"],
        "voice_tag": voice_tag,
    }
    meta_path = OUT_DIR / "metadata.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[5/5] Saved metadata -> {meta_path}")


if __name__ == "__main__":
    main()
