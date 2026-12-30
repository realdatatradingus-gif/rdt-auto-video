#!/usr/bin/env python3
"""
Real Data Trading — Storyline v2.1 Animated Open-Loop Backtest Engine
- Real 15-year historical daily market data via yfinance (strict zero-lookahead: signal.shift(1))
- 5 high-demand strategy myth-tests with unique story hooks
- STRICT NO-SPOILER / OPEN-LOOP RULE:
  * Scene 1 & Thumbnail withhold ending $ totals and winner
  * Scene 3 pauses equity race at 72% inside a locked mystery zone
  * Scene 4 & 5 build pain/conflict (drawdown + worst vs best year)
  * Scene 6 reveals final scorecard row-by-row with winner celebration
- FULL MOTION QUANT-LAB PRO ANIMATIONS (zero frozen frames):
  * Drifting parallax grid + floating data particles on every frame
  * Ease-out cubic card slide-ins, sequential rule reveals, animated flow connectors
  * Pulsing radar glows on live curve tips, moving scan beam, eased P&L bar growth
  * Sequential row-by-row final reveal with animated gold border pulse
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
        "badge": "15Y MYTH TEST",
        "thumb_hook": "GENIUS RULE OR TRAP?",
        "title": "Does the Famous Golden Cross Actually Beat Buy & Hold? (15Y Test)",
        "entry": "50-day SMA crosses above 200-day SMA",
        "exit": "50-day SMA drops below 200-day SMA",
        "hook_myth": (
            "Every time financial TV screams Golden Cross, millions of traders act like a guaranteed "
            "bull market just started. It sounds dead simple: buy when the 50-day average crosses above "
            "the 200-day, step aside when it drops back below."
        ),
        "hook_question": (
            "But does waiting for confirmation actually protect your money — or quietly cost you a fortune "
            "over fifteen years of real S&P 500 history?"
        ),
        "years": 15,
    },
    {
        "id": "rsi_mean_rev",
        "ticker": "QQQ",
        "label": "Nasdaq-100 (QQQ)",
        "hero": "RSI-14 TEST",
        "badge": "15Y MYTH TEST",
        "thumb_hook": "SMART OR TOO LATE?",
        "title": "I Tested the Viral RSI Strategy on 15 Years of Nasdaq Data",
        "entry": "Buy when RSI(14) drops below 35 (oversold bounce)",
        "exit": "Exit to cash when RSI(14) climbs above 70",
        "hook_myth": (
            "Open any trading feed and you will hear the same promise: buy when RSI screams oversold, "
            "sell when it hits overbought, and repeat your way to easy profits. On a hand-picked screenshot, "
            "it looks effortless."
        ),
        "hook_question": (
            "So what really happens when you stop cherry-picking and run RSI-14 blindly through fifteen "
            "brutal years of Nasdaq rallies and crashes?"
        ),
        "years": 15,
    },
    {
        "id": "tqqq_sma200",
        "ticker": "TQQQ",
        "label": "3x Nasdaq (TQQQ)",
        "hero": "3X TQQQ",
        "badge": "CRASH TEST",
        "thumb_hook": "SURVIVE OR WIPE OUT?",
        "title": "Can a 200-Day Escape Rule Actually Save 3x Leveraged TQQQ?",
        "entry": "Hold TQQQ when price closes above its 200-day SMA",
        "exit": "Move to cash when price closes below its 200-day SMA",
        "hook_myth": (
            "Three-times leveraged Nasdaq looks like a cheat code during bull runs — right until a real "
            "bear market cuts it to shreds. Retail traders swear one simple escape hatch solves it: "
            "hold above the 200-day average, hide in cash below it."
        ),
        "hook_question": (
            "Does that one moving average truly tame a three-times leveraged monster, or do choppy "
            "whipsaws bleed the strategy dry?"
        ),
        "years": 15,
    },
    {
        "id": "gold_sma200",
        "ticker": "GLD",
        "label": "Gold (GLD)",
        "hero": "GOLD 200-SMA",
        "badge": "15Y MYTH TEST",
        "thumb_hook": "SAFE HAVEN OR DEAD MONEY?",
        "title": "The Boring Gold Rule Tested Over 15 Years of Real Market Data",
        "entry": "Hold Gold (GLD) when close is above 200-day SMA",
        "exit": "Switch to cash when close falls below 200-day SMA",
        "hook_myth": (
            "Gold has a reputation for sleeping for years and suddenly waking up when panic hits. "
            "Trend followers claim you can dodge those dead years by only owning gold when it sits "
            "above its 200-day moving average."
        ),
        "hook_question": (
            "If you put ten thousand dollars into that boring rule instead of just holding gold, "
            "do you actually walk away richer — or trapped on the sidelines?"
        ),
        "years": 15,
    },
    {
        "id": "macd_cross",
        "ticker": "SPY",
        "label": "S&P 500 (SPY)",
        "hero": "MACD MYTH",
        "badge": "15Y MYTH TEST",
        "thumb_hook": "EDGE OR WHIPSAW TRAP?",
        "title": "Does the Classic MACD Crossover Still Work? (15Y Real Data)",
        "entry": "MACD (12,26) line above 9-day Signal line",
        "exit": "MACD line drops below 9-day Signal line",
        "hook_myth": (
            "Almost every beginner starts with the same classic indicator: the MACD crossover. "
            "Tutorials make it sound foolproof — green cross means go, red cross means run."
        ),
        "hook_question": (
            "When we run that exact textbook signal on fifteen years of real S&P 500 prices with zero "
            "hindsight, does it actually earn its fame?"
        ),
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

# Deterministic ambient particles so every frame has smooth parallax motion
PARTICLES = [
    ((i * 197) % W, (i * 113) % H, 12 + (i % 5) * 6, 2 + (i % 3))
    for i in range(28)
]


def ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def pulse(t: float, speed: float = 3.0) -> float:
    return 0.5 + 0.5 * math.sin(t * speed)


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
        raw = (close.rolling(50).mean() > close.rolling(200).mean()).astype(float)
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
        macd = close.ewm(span=12, adjust=False).mean() - close.ewm(span=26, adjust=False).mean()
        raw = (macd > macd.ewm(span=9, adjust=False).mean()).astype(float)
    else:
        raw = (close > close.rolling(200).mean()).astype(float)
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

    bh_rets, st_rets = rets, rets * sig
    bh_eq, st_eq = (1.0 + bh_rets).cumprod(), (1.0 + st_rets).cumprod()
    n_years = max(1.0, len(close) / 252.0)

    def stats(eq: pd.Series, r: pd.Series) -> dict:
        final = float(eq.iloc[-1])
        cagr = (final ** (1.0 / n_years) - 1.0) * 100.0
        dd_s = ((eq / eq.cummax()) - 1.0) * 100.0
        vol = float(r.std() * np.sqrt(252.0))
        sharpe = float((r.mean() * 252.0) / vol) if vol > 1e-9 else 0.0
        return {"final": round(final * 10000), "cagr": round(cagr, 1), "dd": round(float(dd_s.min()), 1), "sharpe": round(sharpe, 2), "dd_series": dd_s}

    bh_s, st_s = stats(bh_eq, bh_rets), stats(st_eq, st_rets)
    bh_yr = (1.0 + bh_rets).groupby(bh_rets.index.year).prod() - 1.0
    st_yr = (1.0 + st_rets).groupby(st_rets.index.year).prod() - 1.0
    years_list = sorted(set(bh_yr.index).intersection(set(st_yr.index)))[-12:]
    annual_bh = [round(float(bh_yr.loc[y]) * 100.0, 1) for y in years_list]
    annual_st = [round(float(st_yr.loc[y]) * 100.0, 1) for y in years_list]
    win_years = sum(1 for a, b in zip(annual_st, annual_bh) if a >= b)
    worst_idx, best_idx = int(np.argmin(annual_bh)), int(np.argmax(annual_bh))
    idx = np.linspace(0, len(close) - 1, 180).astype(int)

    return {
        "ticker": cfg["ticker"], "label": cfg["label"], "hero": cfg["hero"],
        "badge": cfg["badge"], "thumb_hook": cfg["thumb_hook"],
        "hook_myth": cfg["hook_myth"], "hook_question": cfg["hook_question"],
        "entry": cfg["entry"], "exit": cfg["exit"], "years": round(n_years, 1),
        "bh_final": bh_s["final"], "bh_cagr": bh_s["cagr"], "bh_dd": bh_s["dd"], "bh_sharpe": bh_s["sharpe"],
        "st_final": st_s["final"], "st_cagr": st_s["cagr"], "st_dd": st_s["dd"], "st_sharpe": st_s["sharpe"],
        "switches": int((sig.diff().abs() > 0).sum()),
        "time_in": round(float(sig.mean() * 100.0), 1),
        "win_years": win_years, "total_years_shown": len(years_list),
        "years_labels": [str(y) for y in years_list],
        "annual_bh": annual_bh, "annual_st": annual_st,
        "worst_year": str(years_list[worst_idx]), "worst_bh": annual_bh[worst_idx], "worst_st": annual_st[worst_idx],
        "best_year": str(years_list[best_idx]), "best_bh": annual_bh[best_idx], "best_st": annual_st[best_idx],
        "bh_curve": [float(bh_eq.iloc[i]) * 10000 for i in idx],
        "st_curve": [float(st_eq.iloc[i]) * 10000 for i in idx],
        "bh_dd_curve": [float(bh_s["dd_series"].iloc[i]) for i in idx],
        "st_dd_curve": [float(st_s["dd_series"].iloc[i]) for i in idx],
    }


def build_script(data: dict) -> str:
    better_ret = "simple Buy and Hold" if data["bh_final"] >= data["st_final"] else f"the {data['hero']} rule"
    dd_diff = round(abs(data["bh_dd"]) - abs(data["st_dd"]), 1)
    if dd_diff > 0:
        dd_story = f"And here is where the rule earns some respect — it cut the worst peak-to-trough drop by {dd_diff} percentage points compared to just holding through the panic."
    else:
        dd_story = f"And here is the twist nobody expects — it did not even protect you better. Its worst drawdown was actually {abs(dd_diff)} percentage points deeper than simply holding."
    gap = abs(data["bh_final"] - data["st_final"])
    gap_note = f"That is a massive {gap:,} dollar gap between the two accounts." if gap >= 1000 else f"The final gap came down to just {gap:,} dollars."

    return (
        f"{data['hook_myth']} {data['hook_question']} "
        f"We put ten thousand dollars on the line across {data['years']} years of real {data['label']} closing prices — no hand-picked streaks, no deleted crash months. "
        f"We are holding the final dollar totals until the scorecard at the very end, because the real story is how this rule behaves when markets actually break. "
        f"Quick note: this is an educational backtest, not financial advice. "
        f"First, here is the exact deal we coded so there is zero room to cheat. "
        f"We enter when: {data['entry']}. We step out when: {data['exit']}. "
        f"Every signal runs on today's close and only takes effect on the next trading day. "
        f"That means zero peeking at tomorrow's price — every false breakout, every whipsaw, and every boring sideways month counts in full. "
        f"Now watch both ten-thousand-dollar accounts start climbing from the same line. "
        f"Over this entire stretch, the {data['hero']} rule only stayed invested {data['time_in']} percent of the time, jumping in and out {data['switches']} times total. "
        f"On paper, stepping aside during scary headlines sounds brilliant. In reality, every trip to cash carries a hidden gamble: what if the sharpest rebound of the decade fires off while you are still waiting for your signal to turn green? "
        f"I am pausing the finish line right here — because before we see who walked away with more cash, you need to see the pain it took to get there. "
        f"This underwater chart is the part most trading clips skip. Anybody can cheer for a rising equity line, but drawdown decides whether a real human actually sticks with a system or panics at the worst possible week. "
        f"Buy and Hold forced investors to stare down a brutal peak-to-trough drop of {data['bh_dd']} percent. Compare that against the {data['hero']} rule's worst drop of {data['st_dd']} percent. {dd_story} "
        f"Now zoom into the individual calendar years — the last {data['total_years_shown']} years side by side. Two extreme years tell almost the whole story. "
        f"In {data['worst_year']}, the nastiest selloff of the set, Buy and Hold fell {data['worst_bh']} percent, while the rule finished that same year at {data['worst_st']} percent. "
        f"Now flip it around to {data['best_year']}, the strongest run of the group. Buy and Hold surged {data['best_bh']} percent — versus {data['best_st']} percent for the rule. "
        f"Across all {data['total_years_shown']} years, the strategy beat or tied Buy and Hold in {data['win_years']} of them. And remember, every extra switch adds taxes and slippage that are not even deducted here. "
        f"Alright — time to unlock the final scorecard and settle the bet. "
        f"Starting with ten thousand dollars on {data['label']}, simple Buy and Hold finished at {data['bh_final']:,} dollars — compounding at {data['bh_cagr']} percent a year with a {data['bh_sharpe']} Sharpe ratio. "
        f"The {data['hero']} rule finished at {data['st_final']:,} dollars — compounding at {data['st_cagr']} percent a year with a {data['st_sharpe']} Sharpe ratio across {data['switches']} switches. "
        f"{gap_note} So on raw ending dollars, the winner is {better_ret}. "
        f"The real takeaway is simple: no famous indicator is magic. Before risking real capital on any rule from social media, test it across full crashes and melt-ups — and decide which kind of pain you can actually survive. "
        f"Subscribe to Real Data Trading for the next viral strategy put under the microscope."
    )


def build_description(data: dict) -> str:
    return (
        f"We tested {data['hero']} on {data['years']} years of real {data['label']} ({data['ticker']}) historical data with strict zero-lookahead execution.\n\n"
        f"Exact Rules:\n• Entry: {data['entry']}\n• Exit: {data['exit']}\n• Execution: Signal on close applies to next day return (no hindsight bias)\n\n"
        f"Full Results ($10,000 Starting Capital):\n"
        f"• Buy & Hold: ${data['bh_final']:,} | CAGR {data['bh_cagr']}% | Max DD {data['bh_dd']}% | Sharpe {data['bh_sharpe']}\n"
        f"• {data['hero']}: ${data['st_final']:,} | CAGR {data['st_cagr']}% | Max DD {data['st_dd']}% | Sharpe {data['st_sharpe']}\n"
        f"• Time in Market: {data['time_in']}% | Total Switches: {data['switches']} | Beat/Tie Years: {data['win_years']}/{data['total_years_shown']}\n"
        f"• Worst Year ({data['worst_year']}): BH {data['worst_bh']}% vs Rule {data['worst_st']}%\n"
        f"• Best Year ({data['best_year']}): BH {data['best_bh']}% vs Rule {data['best_st']}%\n\n"
        f"Data source: Yahoo Finance ({data['ticker']}). Educational backtest only — not financial advice.\n\n{DISCLAIMER}"
    )


def render_thumbnail(data: dict, out_png: Path) -> None:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for gx in range(0, W, 64):
        d.line([(gx, 0), (gx, H)], fill=(15, 22, 36), width=1)
    for gy in range(0, H, 64):
        d.line([(0, gy), (W, gy)], fill=(15, 22, 36), width=1)
    d.rectangle([0, 0, 14, H], fill=GOLD)
    d.rounded_rectangle([W - 335, 42, W - 44, 110], radius=34, fill=PANEL, outline=CYAN, width=3)
    d.text((W - 306, 58), data["badge"], fill=CYAN, font=load_font(28, True))
    d.text((64, 48), data["hero"], fill=WHITE, font=load_font(94, True))
    d.text((68, 166), data["thumb_hook"], fill=GOLD, font=load_font(54, True))

    d.rounded_rectangle([64, 260, 410, 384], radius=16, fill=PANEL, outline=CYAN, width=3)
    d.text((88, 276), "STARTING CAPITAL", fill=CYAN, font=load_font(22, True))
    d.text((88, 310), "$10,000", fill=WHITE, font=load_font(50, True))

    d.rounded_rectangle([432, 260, 778, 384], radius=16, fill=PANEL, outline=GREEN, width=3)
    d.text((456, 276), "15Y FINAL VALUE", fill=GREEN, font=load_font(22, True))
    d.text((454, 314), "$??? vs $???", fill=GOLD, font=load_font(42, True))

    d.rounded_rectangle([800, 260, W - 48, 384], radius=16, fill=PANEL, outline=RED, width=3)
    d.text((824, 276), "WORST CRASH", fill=RED, font=load_font(22, True))
    d.text((824, 310), f"{data['bh_dd']}%", fill=RED, font=load_font(50, True))

    bh, st = data["bh_curve"], data["st_curve"]
    cutoff = max(10, int(len(bh) * 0.74))
    max_val = max(max(bh[:cutoff]), max(st[:cutoff])) * 1.15
    min_val = min(min(bh[:cutoff]), min(st[:cutoff])) * 0.90
    x0, y0, cw, ch = 64, 424, W - 128, 248

    def map_pt(i: int, val: float) -> tuple[float, float]:
        return x0 + (i / (len(bh) - 1)) * cw, y0 + ch - ((val - min_val) / max(1.0, (max_val - min_val))) * ch

    bh_pts = [map_pt(i, bh[i]) for i in range(cutoff)]
    st_pts = [map_pt(i, st[i]) for i in range(cutoff)]
    d.line(bh_pts, fill=(0, 120, 160), width=14)
    d.line(bh_pts, fill=CYAN, width=6)
    d.line(st_pts, fill=(0, 130, 65), width=14)
    d.line(st_pts, fill=GREEN, width=6)

    split_x = int(x0 + (cutoff / (len(bh) - 1)) * cw)
    d.rounded_rectangle([split_x + 8, y0, x0 + cw, y0 + ch], radius=18, fill=(18, 24, 38), outline=GOLD, width=4)
    d.text((split_x + 114, y0 + 60), "?", fill=GOLD, font=load_font(104, True))
    d.text((split_x + 42, y0 + 188), "REAL VERDICT", fill=WHITE, font=load_font(26, True))
    img.save(str(out_png), format="PNG", optimize=True)


async def synth_tts(text: str, voice: str, out_mp3: Path) -> None:
    import edge_tts
    await edge_tts.Communicate(text=text, voice=voice, rate="+2%").save(str(out_mp3))


def get_duration(media_path: Path) -> float:
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(media_path)], text=True).strip())


def draw_chrome(d: ImageDraw.ImageDraw, t: float, prog: float, chapter: str, data: dict, fonts: dict) -> None:
    # Drifting grid + floating parallax particles
    ox, oy = int(t * 22) % 64, int(t * 10) % 64
    for gx in range(-64, W + 64, 64):
        d.line([(gx + ox, 0), (gx + ox, H)], fill=(14, 21, 36), width=1)
    for gy in range(-64, H + 64, 64):
        d.line([(0, gy + oy), (W, gy + oy)], fill=(14, 21, 36), width=1)
    for px, py, spd, r in PARTICLES:
        cx = int((px + t * spd) % W)
        cy = int((py - t * spd * 0.4) % H)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(28, 56, 86))

    # Animated header bar with live pulse dot
    d.rounded_rectangle([36, 22, W - 36, 98], radius=14, fill=PANEL, outline=GRID, width=2)
    dot_col = GREEN if pulse(t, 4.5) > 0.35 else (18, 90, 58)
    d.ellipse([54, 51, 70, 67], fill=dot_col)
    d.text((84, 36), f"REAL DATA TRADING  •  {data['label'].upper()}  •  {chapter}", fill=CYAN, font=fonts["tag"])
    d.text((W - 240, 36), f"{int(prog * 100):02d}% COMPLETE", fill=GOLD, font=fonts["tag"])

    # Bottom glowing progress track
    d.rectangle([36, H - 28, W - 36, H - 18], fill=GRID)
    fill_x = 36 + int((W - 72) * prog)
    d.rectangle([36, H - 28, fill_x, H - 18], fill=CYAN)
    d.ellipse([fill_x - 7, H - 30, fill_x + 7, H - 16], fill=GOLD)
    d.text((36, H - 54), f"Zero-Lookahead Backtest  •  Yahoo Finance ({data['ticker']})  •  Educational Only", fill=MUTED, font=fonts["sm"])


def draw_radar_dot(d: ImageDraw.ImageDraw, x: float, y: float, col: tuple, t: float, phase: float = 0.0) -> None:
    p = (t * 1.4 + phase) % 1.0
    rad = 8 + int(p * 22)
    d.ellipse([x - rad, y - rad, x + rad, y + rad], outline=col, width=2)
    d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=col)


def render_video(data: dict, audio_path: Path, out_mp4: Path) -> None:
    duration = get_duration(audio_path)
    total_frames = max(1, int(math.ceil(duration * FPS)))
    fonts = {
        "tag": load_font(22, True), "sm": load_font(20, False), "sub": load_font(26, False),
        "h1": load_font(62, True), "h2": load_font(42, True), "big": load_font(54, True),
        "card_lbl": load_font(22, True), "huge": load_font(90, True),
    }
    bh, st = data["bh_curve"], data["st_curve"]
    cutoff = max(10, int(len(bh) * 0.72))
    max_eq, min_eq = max(max(bh), max(st)) * 1.12, min(min(bh), min(st)) * 0.90
    bh_dd, st_dd = data["bh_dd_curve"], data["st_dd_curve"]
    min_dd = min(min(bh_dd), min(st_dd), -5.0) * 1.12
    worst_dd_i = int(np.argmin(bh_dd))

    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(audio_path), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for frame_idx in range(total_frames):
            t = frame_idx / FPS
            prog = t / max(0.1, duration)
            img = Image.new("RGB", (W, H), BG)
            d = ImageDraw.Draw(img)

            if prog < 0.16:
                # SCENE 1: Animated Open-Loop Myth Hook (slide-in cards + pulsing VS ring + scan beam)
                sp = prog / 0.16
                e_in = ease_out_cubic(sp * 4.0)
                slide_l = int((1.0 - e_in) * -90)
                slide_r = int((1.0 - e_in) * 90)
                slide_b = int((1.0 - ease_out_cubic(max(0.0, sp - 0.12) * 3.5)) * 70)

                draw_chrome(d, t, prog, "THE MYTH", data, fonts)
                d.text((64, 128), f"{data['hero']} — {data['thumb_hook']}", fill=GOLD, font=fonts["h2"])

                # Moving scan line across cards
                d.rounded_rectangle([64 + slide_l, 206, 616 + slide_l, 476], radius=22, fill=PANEL, outline=CYAN, width=3)
                d.text((98 + slide_l, 240), "BUY & HOLD  (START)", fill=CYAN, font=fonts["card_lbl"])
                d.text((98 + slide_l, 294), "$10,000 → $???", fill=WHITE, font=fonts["h1"])
                d.text((98 + slide_l, 392), f"Full {data['years']}Y real {data['ticker']} close prices", fill=MUTED, font=fonts["sub"])

                d.rounded_rectangle([664 + slide_r, 206, W - 64 + slide_r, 476], radius=22, fill=PANEL, outline=GOLD, width=3)
                d.text((698 + slide_r, 240), f"{data['hero']}  (START)", fill=GOLD, font=fonts["card_lbl"])
                d.text((698 + slide_r, 294), "$10,000 → $???", fill=WHITE, font=fonts["h1"])
                d.text((698 + slide_r, 392), "Zero hindsight  •  No cherry-picking", fill=MUTED, font=fonts["sub"])

                # Pulsing center VS badge
                vs_r = 34 + int(pulse(t, 5.0) * 8)
                d.ellipse([640 - vs_r, 341 - vs_r, 640 + vs_r, 341 + vs_r], fill=(18, 26, 44), outline=GOLD, width=4)
                d.text((619, 326), "VS", fill=WHITE, font=fonts["tag"])

                # Animated bottom lock banner
                scan_x = 64 + int(((t * 260) % (W - 220)))
                d.rounded_rectangle([64, 510 + slide_b, W - 64, 622 + slide_b], radius=16, fill=(22, 18, 12), outline=GOLD, width=2)
                d.rectangle([scan_x, 514 + slide_b, scan_x + 80, 618 + slide_b], fill=(42, 34, 18))
                d.text((98, 548 + slide_b), "FINAL DOLLAR VERDICT LOCKED UNTIL CHAPTER 6  •  WHO SURVIVES?", fill=GOLD, font=fonts["sub"])

            elif prog < 0.28:
                # SCENE 2: Sequential Animated Rule Reveals + Animated Flow Connectors
                sp = (prog - 0.16) / 0.12
                draw_chrome(d, t, prog, "EXACT RULES (NO CHEATING)", data, fonts)
                cards = [
                    ("1. ENTRY RULE", data["entry"], GREEN, 130, 0.0),
                    ("2. EXIT RULE", data["exit"], RED, 306, 0.22),
                    ("3. ZERO-LOOKAHEAD EXECUTION", "Signal computed at close → applied to next day return (shift 1).", CYAN, 482, 0.44),
                ]
                for idx_c, (heading, body, col, y0, delay) in enumerate(cards):
                    cp = ease_out_cubic((sp - delay) * 3.5)
                    if cp <= 0.01:
                        continue
                    ox = int((1.0 - cp) * 140)
                    d.rounded_rectangle([64 + ox, y0, W - 64 + ox, y0 + 138], radius=18, fill=PANEL, outline=col, width=3)
                    d.text((98 + ox, y0 + 22), heading, fill=col, font=fonts["card_lbl"])
                    d.text((98 + ox, y0 + 66), body[:76], fill=WHITE, font=fonts["sub"])
                    if idx_c < 2 and sp > delay + 0.18:
                        ay = y0 + 140 + int(pulse(t, 6.0) * 12)
                        d.polygon([(632, ay), (648, ay), (640, ay + 12)], fill=GOLD)

            elif prog < 0.50:
                # SCENE 3: Animated Equity Race (Pauses at 72% + Radar Tip Glow + Scanline)
                sp = (prog - 0.28) / 0.22
                draw_chrome(d, t, prog, "MID-RACE TENSION (NO SPOILER)", data, fonts)
                cx0, cy0, cw, ch = 56, 132, 810, 504
                d.rounded_rectangle([36, 118, 888, 650], radius=18, fill=PANEL, outline=GRID, width=2)
                for k in range(5):
                    gy = cy0 + int(ch * k / 4)
                    d.line([(cx0, gy), (cx0 + cw, gy)], fill=GRID, width=1)

                dn = max(2, min(cutoff, int(ease_out_cubic(sp * 1.1) * cutoff)))
                bh_pts = [(cx0 + (i / (len(bh) - 1)) * cw, cy0 + ch - ((bh[i] - min_eq) / max(1.0, max_eq - min_eq)) * (ch - 30) - 10) for i in range(dn)]
                st_pts = [(cx0 + (i / (len(st) - 1)) * cw, cy0 + ch - ((st[i] - min_eq) / max(1.0, max_eq - min_eq)) * (ch - 30) - 10) for i in range(dn)]
                # Vertical tracking scanline at current race front
                d.line([(bh_pts[-1][0], cy0), (bh_pts[-1][0], cy0 + ch)], fill=(45, 70, 96), width=2)
                d.line(bh_pts, fill=(0, 90, 120), width=10)
                d.line(bh_pts, fill=CYAN, width=4)
                d.line(st_pts, fill=(0, 100, 55), width=10)
                d.line(st_pts, fill=GREEN, width=4)
                draw_radar_dot(d, bh_pts[-1][0], bh_pts[-1][1], CYAN, t, 0.0)
                draw_radar_dot(d, st_pts[-1][0], st_pts[-1][1], GREEN, t, 0.5)

                split_x = int(cx0 + (cutoff / (len(bh) - 1)) * cw)
                glow_w = 3 + (2 if pulse(t, 4.0) > 0.5 else 0)
                d.rounded_rectangle([split_x + 6, cy0 + 28, cx0 + cw - 8, cy0 + ch - 12], radius=14, fill=(18, 24, 38), outline=GOLD, width=glow_w)
                d.text((split_x + 68, cy0 + 185 + int(math.sin(t * 4.0) * 6)), "?", fill=GOLD, font=fonts["huge"])
                d.text((split_x + 26, cy0 + 298), "FINISH IN CH. 6", fill=WHITE, font=fonts["tag"])

                d.text((cx0 + 10, cy0 - 2), "■ Buy & Hold", fill=CYAN, font=fonts["sm"])
                d.text((cx0 + 180, cy0 - 2), f"■ {data['hero']}", fill=GREEN, font=fonts["sm"])

                d.rounded_rectangle([910, 118, W - 36, 374], radius=18, fill=PANEL, outline=CYAN, width=2)
                d.text((936, 144), "BUY & HOLD", fill=CYAN, font=fonts["card_lbl"])
                d.text((936, 186), f"${int(bh[dn - 1]):,}", fill=WHITE, font=fonts["big"])
                d.text((936, 266), "Time in Market: 100%", fill=MUTED, font=fonts["sub"])
                d.text((936, 308), "Final: LOCKED (Ch. 6)", fill=GOLD, font=fonts["sm"])

                d.rounded_rectangle([910, 394, W - 36, 650], radius=18, fill=PANEL, outline=GREEN, width=2)
                d.text((936, 420), data["hero"], fill=GREEN, font=fonts["card_lbl"])
                d.text((936, 462), f"${int(st[dn - 1]):,}", fill=WHITE, font=fonts["big"])
                d.text((936, 542), f"Time in: {data['time_in']}%", fill=MUTED, font=fonts["sub"])
                d.text((936, 584), f"Switches: {data['switches']} total", fill=GOLD, font=fonts["sm"])

            elif prog < 0.67:
                # SCENE 4: Animated Underwater Drawdown + Worst Crash Radar Alert
                sp = (prog - 0.50) / 0.17
                draw_chrome(d, t, prog, "THE PAIN TEST (DRAWDOWN)", data, fonts)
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
                draw_radar_dot(d, b_pts[-1][0], b_pts[-1][1], RED, t, 0.0)
                if dn > worst_dd_i:
                    wx, wy = b_pts[worst_dd_i]
                    draw_radar_dot(d, wx, wy, GOLD, t, 0.3)
                    d.text((max(cx0 + 10, wx - 70), min(540, wy + 18)), f"WORST: {data['bh_dd']}%", fill=GOLD, font=fonts["sm"])
                d.text((cx0 + 18, 590), f"■ Buy & Hold Max Crash: {data['bh_dd']}%", fill=RED, font=fonts["sub"])
                d.text((cx0 + 540, 590), f"■ {data['hero']} Max Crash: {data['st_dd']}%", fill=GREEN, font=fonts["sub"])

            elif prog < 0.84:
                # SCENE 5: Eased Growing Year-by-Year P&L Bars
                sp = (prog - 0.67) / 0.17
                draw_chrome(d, t, prog, "CRASH vs MELT-UP YEARS", data, fonts)
                d.rounded_rectangle([36, 118, W - 36, 650], radius=18, fill=PANEL, outline=GRID, width=2)
                yrs = data["years_labels"]
                ab, ast = data["annual_bh"], data["annual_st"]
                n = len(yrs)
                max_abs = max(max(abs(v) for v in ab), max(abs(v) for v in ast), 10.0) * 1.15
                mid_y, bar_h_max = 395, 200
                d.line([(68, mid_y), (W - 68, mid_y)], fill=WHITE, width=2)
                slot_w = (W - 140) / max(1, n)
                for i in range(n):
                    bp = ease_out_cubic((sp - (i / n) * 0.55) * 3.2)
                    if bp <= 0.01:
                        continue
                    bx = 76 + i * slot_w
                    bw = max(8, int(slot_w * 0.34))
                    bh_px = int((ab[i] / max_abs) * bar_h_max * bp)
                    st_px = int((ast[i] / max_abs) * bar_h_max * bp)
                    y_top, y_bot = (mid_y - bh_px, mid_y) if bh_px >= 0 else (mid_y, mid_y - bh_px)
                    d.rectangle([bx, y_top, bx + bw, y_bot], fill=CYAN)
                    y_top2, y_bot2 = (mid_y - st_px, mid_y) if st_px >= 0 else (mid_y, mid_y - st_px)
                    d.rectangle([bx + bw + 3, y_top2, bx + 2 * bw + 3, y_bot2], fill=GREEN if ast[i] >= 0 else RED)
                    d.text((bx, 608), yrs[i][2:], fill=GOLD if yrs[i] in (data["worst_year"], data["best_year"]) else MUTED, font=fonts["sm"])
                d.text((76, 138), f"Worst ({data['worst_year']}): BH {data['worst_bh']}% vs Rule {data['worst_st']}%   |   Best ({data['best_year']}): BH {data['best_bh']}% vs Rule {data['best_st']}%", fill=GOLD, font=fonts["sm"])

            else:
                # SCENE 6: Dramatic Sequential Row-by-Row Final Reveal + Winner Pulse
                sp = (prog - 0.84) / 0.16
                draw_chrome(d, t, prog, "FINAL REVEAL & SCORECARD", data, fonts)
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
                    rp = ease_out_cubic((sp - idx_r * 0.08) * 5.0)
                    if rp <= 0.01:
                        continue
                    rx = int((1.0 - rp) * 60)
                    ry = 204 + idx_r * 54
                    d.line([(96, ry - 8), (W - 96, ry - 8)], fill=GRID, width=1)
                    d.text((108 + rx, ry), k_txt, fill=WHITE, font=fonts["sub"])
                    d.text((540 + rx, ry), b_txt, fill=CYAN, font=fonts["sub"])
                    d.text((870 + rx, ry), s_txt, fill=GREEN, font=fonts["sub"])

                if sp > 0.45:
                    winner = "BUY & HOLD" if data["bh_final"] >= data["st_final"] else data["hero"]
                    bw_w = 2 + (3 if pulse(t, 6.0) > 0.5 else 0)
                    d.rounded_rectangle([64, 560, W - 64, 646], radius=16, fill=(14, 28, 22), outline=GOLD, width=bw_w)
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
    print(f"[2/5] Synthesizing Open-Loop Storyline v2.1 voiceover ({len(script.split())} words)...")
    asyncio.run(synth_tts(script, voice, audio_path))

    safe_title = "".join(ch for ch in title if ch.isalnum() or ch in (" ", "-", "_")).strip()
    mp4_path = OUT_DIR / f"{safe_title}.mp4"
    thumb_path = OUT_DIR / "thumbnail.png"

    print(f"[3/5] Rendering animated 6-scene MP4 -> {mp4_path.name}")
    render_video(data, audio_path, mp4_path)
    print(f"      Rendered {mp4_path.stat().st_size / (1024 * 1024):.2f} MB OK")

    print(f"[4/5] Rendering no-spoiler high-CTR thumbnail -> {thumb_path.name}")
    render_thumbnail(data, thumb_path)

    meta = {
        "title": title, "description": build_description(data), "filename": mp4_path.name,
        "mp4_path": str(mp4_path), "thumb_path": str(thumb_path), "thumb_filename": thumb_path.name,
        "ticker": cfg["ticker"], "strategy_id": cfg["id"], "voice_tag": voice_tag,
    }
    meta_path = OUT_DIR / "metadata.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[5/5] Saved metadata -> {meta_path}")


if __name__ == "__main__":
    main()
