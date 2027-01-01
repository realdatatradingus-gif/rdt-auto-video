#!/usr/bin/env python3
"""
Real Data Trading — Storyline v3 (8–10 Min Deep-Quant + Thumbnail v3)
- Pulls real 15-year daily market data via yfinance (strict zero-lookahead: signal.shift(1))
- 9 dynamic animated scenes (~1,350–1,550 spoken words = ~8.5–9.5 min @ edge-tts +2%):
  1) Open-Loop Myth Hook (no spoilers)      2) Exact Rules (zero lookahead)
  3) Equity Race Tension (paused at 72%)    4) Underwater Drawdown Pain Chart
  5) Year-by-Year Crash vs Melt-Up          6) 3-Market Cross-Test (SPY/QQQ/GLD)
  7) Slippage/Fee Friction Stress Test      8) Parameter Sensitivity Sweep
  9) Final Scorecard & Dollar Reveal
- Thumbnail v3 (fixes Dec 30 VidIQ 27/100 audit):
  * Calm dark spotlight background (no neon grid clutter)
  * ONE dominant focal chart + glowing red/gold mystery drop
  * Bold directional arrow pointing straight at the key '?' / crash zone
  * Max 2–4 punchy words, zero human avatars, zero ending $ spoilers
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
BASE_FEE = 0.001  # 0.10% (10 bps) realistic default friction per switch leg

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
        "tags": ["golden cross", "50 day moving average", "200 day moving average", "spy backtest", "s&p 500", "buy and hold", "trading strategy", "real data trading"],
        "ticker": "SPY",
        "cross_tickers": ["SPY", "QQQ", "GLD"],
        "label": "S&P 500 (SPY)",
        "hero": "GOLDEN CROSS",
        "short_cta": "$10K → ???",
        "title": "Does the Famous Golden Cross Actually Beat Buy & Hold? (15Y Deep Test)",
        "entry": "50-day SMA crosses above 200-day SMA",
        "exit": "50-day SMA drops below 200-day SMA",
        "hook_myth": (
            "Every time financial TV screams Golden Cross, millions of traders act like a guaranteed "
            "bull market just started. It sounds dead simple: buy when the 50-day average crosses above "
            "the 200-day, step aside when it drops back below."
        ),
        "hook_question": (
            "But does waiting for confirmation actually protect your money — or quietly cost you a fortune "
            "over fifteen years of real market history across stocks, tech, and gold?"
        ),
        "variants": [("Fast 20/100", "20/100"), ("Default 50/200", "50/200"), ("Slow 100/200", "100/200")],
        "years": 15,
    },
    {
        "id": "rsi_mean_rev",
        "tags": ["rsi strategy", "rsi 14", "qqq backtest", "nasdaq 100", "mean reversion", "algorithmic trading", "trading backtest", "real data trading"],
        "ticker": "QQQ",
        "cross_tickers": ["QQQ", "SPY", "GLD"],
        "label": "Nasdaq-100 (QQQ)",
        "hero": "RSI-14 TEST",
        "short_cta": "$10K → ???",
        "title": "I Stress-Tested the Viral RSI Strategy on 15 Years of Market Data",
        "entry": "Buy when RSI(14) drops below 35 (oversold bounce)",
        "exit": "Exit to cash when RSI(14) climbs above 70",
        "hook_myth": (
            "Open any trading feed and you will hear the same promise: buy when RSI screams oversold, "
            "sell when it hits overbought, and repeat your way to easy profits. On a hand-picked screenshot, "
            "it looks effortless."
        ),
        "hook_question": (
            "So what really happens when you stop cherry-picking and run RSI-14 blindly through fifteen "
            "brutal years of rallies, crashes, real trading fees, and three different markets?"
        ),
        "variants": [("Tight 30/65", "30/65"), ("Default 35/70", "35/70"), ("Loose 40/75", "40/75")],
        "years": 15,
    },
    {
        "id": "tqqq_sma200",
        "tags": ["tqqq", "tqqq strategy", "200 day moving average", "leveraged etf", "qqq", "nasdaq 100", "crash protection", "real data trading"],
        "ticker": "TQQQ",
        "cross_tickers": ["TQQQ", "QQQ", "SPY"],
        "label": "3x Nasdaq (TQQQ)",
        "hero": "3X TQQQ",
        "short_cta": "$10K → ???",
        "title": "Can a 200-Day Escape Rule Actually Save 3x Leveraged TQQQ? (15Y Test)",
        "entry": "Hold TQQQ when price closes above its 200-day SMA",
        "exit": "Move to cash when price closes below its 200-day SMA",
        "hook_myth": (
            "Three-times leveraged Nasdaq looks like a cheat code during bull runs — right until a real "
            "bear market cuts it to shreds. Retail traders swear one simple escape hatch solves it: "
            "hold above the 200-day average, hide in cash below it."
        ),
        "hook_question": (
            "Does that one moving average truly tame a three-times leveraged monster after real fees "
            "and whipsaws — and does the same rule even hold up on QQQ and SPY?"
        ),
        "variants": [("Fast 100-SMA", "100"), ("Default 200-SMA", "200"), ("Slow 250-SMA", "250")],
        "years": 15,
    },
    {
        "id": "gold_sma200",
        "tags": ["gold trading", "gld", "xauusd", "200 day moving average", "gold strategy", "buy and hold", "quantitative trading", "real data trading"],
        "ticker": "GLD",
        "cross_tickers": ["GLD", "SPY", "QQQ"],
        "label": "Gold (GLD)",
        "hero": "GOLD 200-SMA",
        "short_cta": "$10K → ???",
        "title": "The Boring Gold Rule Stress-Tested Over 15 Years of Real Data",
        "entry": "Hold Gold (GLD) when close is above 200-day SMA",
        "exit": "Switch to cash when close falls below 200-day SMA",
        "hook_myth": (
            "Gold has a reputation for sleeping for years and suddenly waking up when panic hits. "
            "Trend followers claim you can dodge those dead years by only owning gold when it sits "
            "above its 200-day moving average."
        ),
        "hook_question": (
            "If you put ten thousand dollars into that boring rule instead of just holding gold — "
            "and account for fees and different lookbacks — do you actually walk away richer?"
        ),
        "variants": [("Fast 100-SMA", "100"), ("Default 200-SMA", "200"), ("Slow 250-SMA", "250")],
        "years": 15,
    },
    {
        "id": "macd_cross",
        "tags": ["macd strategy", "macd crossover", "spy backtest", "s&p 500", "technical indicator", "trading costs", "algorithmic trading", "real data trading"],
        "ticker": "SPY",
        "cross_tickers": ["SPY", "QQQ", "GLD"],
        "label": "S&P 500 (SPY)",
        "hero": "MACD MYTH",
        "short_cta": "$10K → ???",
        "title": "Does the Classic MACD Crossover Still Work After Real Trading Costs?",
        "entry": "MACD (12,26) line above 9-day Signal line",
        "exit": "MACD line drops below 9-day Signal line",
        "hook_myth": (
            "Almost every beginner starts with the same classic indicator: the MACD crossover. "
            "Tutorials make it sound foolproof — green cross means go, red cross means run."
        ),
        "hook_question": (
            "When we run that exact textbook signal on fifteen years of real prices, factor in "
            "transaction costs, and test it across three markets, does it actually earn its fame?"
        ),
        "variants": [("Fast 8/17/9", "8/17/9"), ("Default 12/26/9", "12/26/9"), ("Slow 19/39/9", "19/39/9")],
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

PARTICLES = [((i * 197) % W, (i * 113) % H, 12 + (i % 5) * 6, 2 + (i % 3)) for i in range(28)]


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
    rsi = pd.Series(np.nan, index=close.index, dtype=float)
    valid = gain.notna() & loss.notna()
    zero_loss = valid & (loss == 0.0)
    nz = valid & (loss > 0.0)
    rsi.loc[zero_loss] = np.where(gain.loc[zero_loss] == 0.0, 50.0, 100.0)
    rs = gain.loc[nz] / loss.loc[nz]
    rsi.loc[nz] = 100.0 - (100.0 / (1.0 + rs))
    return rsi


def compute_signal(strat_id: str, close: pd.Series, param: str | None = None) -> pd.Series:
    if strat_id == "golden_cross":
        f_len, s_len = (50, 200) if not param else map(int, param.split("/"))
        raw = (close.rolling(f_len).mean() > close.rolling(s_len).mean()).astype(float)
    elif strat_id == "rsi_mean_rev":
        lo, hi = (35.0, 70.0) if not param else map(float, param.split("/"))
        rsi = compute_rsi(close, 14)
        pos = np.zeros(len(close), dtype=float)
        in_pos = 0.0
        for i, val in enumerate(rsi.values):
            if np.isnan(val):
                pos[i] = 0.0
                continue
            if in_pos == 0.0 and val < lo:
                in_pos = 1.0
            elif in_pos == 1.0 and val > hi:
                in_pos = 0.0
            pos[i] = in_pos
        raw = pd.Series(pos, index=close.index)
    elif strat_id == "macd_cross":
        a, b, c = (12, 26, 9) if not param else map(int, param.split("/"))
        macd = close.ewm(span=a, adjust=False).mean() - close.ewm(span=b, adjust=False).mean()
        raw = (macd > macd.ewm(span=c, adjust=False).mean()).astype(float)
    else:
        win = 200 if not param else int(param)
        raw = (close > close.rolling(win).mean()).astype(float)
    return raw.shift(1).fillna(0.0)


def download_close(ticker: str, years: int, warmup_days: int = 380) -> pd.Series:
    end = dt.date.today()
    start = end - dt.timedelta(days=365 * years + warmup_days)
    df = yf.download(ticker, start=str(start), end=str(end), progress=False, auto_adjust=True)
    if df.empty:
        raise RuntimeError(f"Insufficient market data returned for {ticker}")
    close = df["Close"]
    if isinstance(close, pd.DataFrame):
        close = close.iloc[:, 0]
    close = close.dropna()
    if len(close) < 300:
        raise RuntimeError(f"Insufficient non-NaN market data returned for {ticker}")
    return close


def run_stats(close: pd.Series, sig: pd.Series, fee_per_switch: float = 0.0) -> dict:
    rets = close.pct_change().fillna(0.0)
    turns = sig.diff().abs().fillna(0.0)
    st_rets = rets * sig - turns * fee_per_switch
    eq = (1.0 + st_rets).cumprod()
    n_years = max(1.0, len(close) / 252.0)
    final = max(0.0, float(eq.iloc[-1]))
    cagr = ((final ** (1.0 / n_years) - 1.0) * 100.0) if final > 0.0 else -100.0
    dd_s = ((eq / eq.cummax()) - 1.0) * 100.0
    vol = float(st_rets.std() * np.sqrt(252.0))
    sharpe = float((st_rets.mean() * 252.0) / vol) if vol > 1e-9 else 0.0
    return {
        "final": round(final * 10000),
        "cagr": round(cagr, 1),
        "dd": round(float(dd_s.min()), 1),
        "sharpe": round(sharpe, 2),
        "switches": int((turns > 0).sum()),
        "time_in": round(float(sig.mean() * 100.0), 1),
        "eq": eq,
        "dd_s": dd_s,
        "rets": st_rets,
    }


def _slice_eval(close_full: pd.Series, sig_full: pd.Series, years: int):
    cutoff_dt = close_full.index[-1] - pd.Timedelta(days=365 * years)
    mask = close_full.index >= cutoff_dt
    return close_full.loc[mask], sig_full.loc[mask]


def fetch_backtest(cfg: dict) -> dict:
    close_full = download_close(cfg["ticker"], cfg["years"])
    sig_full = compute_signal(cfg["id"], close_full)
    close, sig = _slice_eval(close_full, sig_full, cfg["years"])
    rets = close.pct_change().fillna(0.0)

    bh_s = run_stats(close, pd.Series(1.0, index=close.index), 0.0)
    st_s = run_stats(close, sig, BASE_FEE)
    n_years = max(1.0, len(close) / 252.0)

    # Annual returns
    bh_yr = (1.0 + rets).groupby(rets.index.year).prod() - 1.0
    st_yr = (1.0 + st_s["rets"]).groupby(st_s["rets"].index.year).prod() - 1.0
    years_list = sorted(set(bh_yr.index).intersection(set(st_yr.index)))[-12:]
    annual_bh = [round(float(bh_yr.loc[y]) * 100.0, 1) for y in years_list]
    annual_st = [round(float(st_yr.loc[y]) * 100.0, 1) for y in years_list]
    win_years = sum(1 for a, b in zip(annual_st, annual_bh) if a >= b)
    worst_idx, best_idx = int(np.argmin(annual_bh)), int(np.argmax(annual_bh))

    # 3-Market Cross-Test (primary ticker marked locked=True to prevent pre-Scene-9 spoiler)
    cross_results = []
    for ct in cfg["cross_tickers"]:
        is_primary = ct == cfg["ticker"]
        c_full = close_full if is_primary else download_close(ct, cfg["years"])
        c_sig_full = compute_signal(cfg["id"], c_full)
        c_close, c_sig = _slice_eval(c_full, c_sig_full, cfg["years"])
        c_bh = run_stats(c_close, pd.Series(1.0, index=c_close.index), 0.0)
        c_st = run_stats(c_close, c_sig, BASE_FEE)
        cross_results.append({
            "ticker": ct,
            "is_primary": is_primary,
            "bh_cagr": c_bh["cagr"],
            "st_cagr": c_st["cagr"],
            "bh_dd": c_bh["dd"],
            "st_dd": c_st["dd"],
            "switches": c_st["switches"],
            "beat_ret": c_st["final"] >= c_bh["final"],
        })

    # Real-World Fee / Slippage Friction Test (0%, 0.10% base, 0.25% heavy per switch)
    fee_results = []
    for label, rate in [("0.00% (Ideal)", 0.0), ("0.10% (Base Net)", BASE_FEE), ("0.25% (Heavy)", 0.0025)]:
        fs = run_stats(close, sig, rate)
        fee_results.append({"label": label, "rate": rate, "final": fs["final"], "cagr": fs["cagr"], "sharpe": fs["sharpe"]})

    # Parameter Sensitivity Sweep (Fast / Default[locked] / Slow)
    param_results = []
    for idx_v, (v_label, v_param) in enumerate(cfg["variants"]):
        vsig_full = compute_signal(cfg["id"], close_full, v_param)
        _, vsig = _slice_eval(close_full, vsig_full, cfg["years"])
        vs = run_stats(close, vsig, BASE_FEE)
        param_results.append({
            "label": v_label, "is_default": idx_v == 1,
            "cagr": vs["cagr"], "dd": vs["dd"], "sharpe": vs["sharpe"],
            "switches": vs["switches"], "final": vs["final"],
        })

    idx = np.linspace(0, len(close) - 1, 180).astype(int)
    return {
        "ticker": cfg["ticker"], "label": cfg["label"], "hero": cfg["hero"], "tags": cfg.get("tags", []), "base_fee_bps": int(BASE_FEE * 10000),
        "short_cta": cfg["short_cta"], "hook_myth": cfg["hook_myth"], "hook_question": cfg["hook_question"],
        "entry": cfg["entry"], "exit": cfg["exit"], "years": round(n_years, 1),
        "bh_final": bh_s["final"], "bh_cagr": bh_s["cagr"], "bh_dd": bh_s["dd"], "bh_sharpe": bh_s["sharpe"],
        "st_final": st_s["final"], "st_cagr": st_s["cagr"], "st_dd": st_s["dd"], "st_sharpe": st_s["sharpe"],
        "switches": st_s["switches"], "time_in": st_s["time_in"],
        "win_years": win_years, "total_years_shown": len(years_list),
        "years_labels": [str(y) for y in years_list],
        "annual_bh": annual_bh, "annual_st": annual_st,
        "worst_year": str(years_list[worst_idx]), "worst_bh": annual_bh[worst_idx], "worst_st": annual_st[worst_idx],
        "best_year": str(years_list[best_idx]), "best_bh": annual_bh[best_idx], "best_st": annual_st[best_idx],
        "cross_results": cross_results, "fee_results": fee_results, "param_results": param_results,
        "bh_curve": [float(bh_s["eq"].iloc[i]) * 10000 for i in idx],
        "st_curve": [float(st_s["eq"].iloc[i]) * 10000 for i in idx],
        "bh_dd_curve": [float(bh_s["dd_s"].iloc[i]) for i in idx],
        "st_dd_curve": [float(st_s["dd_s"].iloc[i]) for i in idx],
    }


def build_scenes(data: dict) -> list[str]:
    """9 exact audio-locked scenes (~1,620 spoken words = ~9.8–10.2 min @ edge-tts +2%), STRICT NO-SPOILER until Scene 9."""
    better_ret = "simple Buy and Hold" if data["bh_final"] >= data["st_final"] else f"the {data['hero']} rule"
    dd_diff = round(abs(data["bh_dd"]) - abs(data["st_dd"]), 1)
    if dd_diff > 0:
        dd_story = f"And this is where the rule earns real credit — it trimmed the worst peak-to-trough drop by {dd_diff} percentage points compared to sitting through the full storm."
    else:
        dd_story = f"And here is the twist almost nobody expects — it did not even protect you better. Its worst drawdown finished {abs(dd_diff)} percentage points deeper than holding straight through."

    # Cross-market summary — NO PRIMARY TICKER SPOILER before Scene 9!
    cr_lines = []
    other_beats = 0
    other_total = 0
    for c in data["cross_results"]:
        if c.get("is_primary"):
            cr_lines.append(
                f"We are keeping {c['ticker']} locked until the final chapter so you do not get spoiled before the full scorecard."
            )
            continue
        other_total += 1
        verdict = "edged out Buy and Hold" if c["beat_ret"] else "lagged Buy and Hold"
        if c["beat_ret"]:
            other_beats += 1
        cr_lines.append(
            f"On {c['ticker']} after ten basis points of friction per switch, Buy and Hold averaged {c['bh_cagr']} percent a year with a {c['bh_dd']} percent max crash, "
            f"while the rule delivered {c['st_cagr']} percent with a {c['st_dd']} percent drop across {c['switches']} switches — meaning it {verdict} on net compounding."
        )
    cross_verdict = (
        f"So across the two companion markets, the rule beat Buy and Hold on net annual return in {other_beats} out of {other_total}."
    )

    # Fee friction summary (relative drag, withholding exact $0-fee ending until Scene 9)
    f0, f1, f2 = data["fee_results"]
    drag_1 = round(f0["cagr"] - f1["cagr"], 2)
    drag_2 = round(f0["cagr"] - f2["cagr"], 2)

    # Parameter sweep summary — mask Default variant to prevent pre-Scene-9 spoiler!
    p_lines = []
    non_def = [p for p in data["param_results"] if not p.get("is_default")]
    for p in data["param_results"]:
        if p.get("is_default"):
            p_lines.append(f"The {p['label']} setting stays locked until Chapter 9.")
        else:
            p_lines.append(
                f"The {p['label']} version compounded at {p['cagr']} percent per year net of fees with a {p['dd']} percent max drop, "
                f"a {p['sharpe']} Sharpe ratio, and {p['switches']} total switches."
            )
    p_spread = round(max(p["cagr"] for p in non_def) - min(p["cagr"] for p in non_def), 1) if non_def else 0.0

    gap = abs(data["bh_final"] - data["st_final"])
    gap_note = f"That is a massive {gap:,} dollar gap between the two accounts." if gap >= 1000 else f"The final gap came down to just {gap:,} dollars."

    return [
        # SCENE 1: Open-Loop Hook + Signature Brand Intro (NO SPOILERS)
        f"{data['hook_myth']} {data['hook_question']} "
        f"Welcome to Real Data Trading, where we backtest viral trading strategies with real historical data and zero hype. "
        f"Let's look at the numbers. "
        f"Most clips on social media stop at one cherry-picked chart and call it proof. "
        f"We are going much deeper today. We put ten thousand dollars on the line across {data['years']} years of real {data['label']} closing prices, "
        f"then we cross-tested the exact same rule on two completely different markets, hit it with realistic trading fees, and swept three parameter settings to see if the edge is real or pure luck. "
        f"We are locking the final ten-thousand-dollar scorecard until the very end of the video, because the real lesson lives in how this system breaks when markets stop cooperating. "
        f"Quick note before we begin: this is pure historical research and education, never financial advice. "

        ,
        # SCENE 2: Exact Rules
        f"First, let's lock down the exact rulebook so there is zero room for hindsight cheating. "
        f"Our entry trigger is straightforward: {data['entry']}. "
        f"Our exit trigger is equally clear: {data['exit']}. "
        f"Now here is the part that separates real backtests from fake YouTube demos. "
        f"Every single signal is calculated after today's market close and only takes effect on the next trading day's return. "
        f"We call that zero-lookahead execution. If a candle flips green at 4 PM, you do not magically collect today's rally — you step in tomorrow, "
        f"with full exposure to every fake breakout, every gap down, and every slow grinding whipsaw over the entire {data['years']} year span. "

        ,
        # SCENE 3: Equity Race Tension (paused at 72%)
        f"Now watch both ten-thousand-dollar accounts leave the starting line together. "
        f"Notice how calmly simple Buy and Hold rides the full wave — it stays invested one hundred percent of the time, zero decisions, zero hesitation. "
        f"By contrast, the {data['hero']} rule only stayed invested {data['time_in']} percent of all trading days, switching back and forth between the market and cash {data['switches']} times total. "
        f"When headlines turn scary and stocks drop week after week, sitting safely in cash feels like a superpower. "
        f"But there is a hidden price to every defensive signal: markets rarely send an invitation before their biggest V-shaped rebounds. "
        f"Wait until you see what happens when a violent rally kicks off while a lagging rule is still trapped on the sidelines. "
        f"I am freezing the race right here before the finish line, because the ending balance means nothing until you inspect the pain, the crash years, the cross-market test, and the fee drag. "

        ,
        # SCENE 4: Drawdown Pain
        f"Take a hard look at the underwater drawdown chart. This is the single visual most strategy sellers quietly leave out of their videos. "
        f"Anyone can brag about an upward sloping equity curve after the fact, but drawdown measures the emotional nightmare of living through it in real time. "
        f"Imagine logging into your brokerage account every Monday morning for months and watching your balance sit well below its old peak while everyone else tells you the market is broken. "
        f"Over this {data['years']} year window, simple Buy and Hold forced investors to survive a maximum peak-to-trough drop of {data['bh_dd']} percent. "
        f"Compare that directly against the {data['hero']} rule's worst drop of {data['st_dd']} percent. "
        f"{dd_story} "
        f"Remember that distinction: a rule can trail on raw profits and still feel far easier for a nervous human to hold during a full-blown panic. "

        ,
        # SCENE 5: Year-by-Year Crash vs Melt-Up
        f"Now let's zoom into each calendar year across the last {data['total_years_shown']} years, side by side. "
        f"Two extreme years expose almost everything you need to know about trend and timing indicators. "
        f"Look at {data['worst_year']}, the nastiest selloff of the stretch. Buy and Hold took a brutal hit of {data['worst_bh']} percent, "
        f"while the rule finished that same calendar year at {data['worst_st']} percent. "
        f"Now swing to the opposite extreme: {data['best_year']}, the strongest surge on the board. "
        f"Buy and Hold jumped {data['best_bh']} percent, compared to {data['best_st']} percent for the rule. "
        f"Count all {data['total_years_shown']} calendar years together and the strategy beat or tied Buy and Hold in {data['win_years']} of them. "
        f"That is the classic tradeoff baked into almost every mechanical filter: it tries to cut off the left tail of devastating losses, "
        f"and in return it often gives up chunks of the explosive rebound months that compound long-term wealth. "

        ,
        # SCENE 6: 3-Market Cross-Test (REAL multi-asset analysis!)
        f"Now let's run the test that instantly destroys overfitted trading strategies: the three-market cross-test. "
        f"If a rule genuinely captures human psychology or market momentum, it should behave sensibly across more than one ticker — not just look great on the single index you picked. "
        f"So we applied the exact same {data['hero']} logic, with zero parameter tweaking, to three distinct assets. "
        f"{' '.join(cr_lines)} "
        f"{cross_verdict} "
        f"Why does that matter so much? Because markets have completely different personalities. Growth-heavy tech rallies harder and snaps back faster, "
        f"broad indexes grind upward with occasional deep bears, and defensive commodities can chop sideways for years before suddenly breaking out. "
        f"A rule that looks like genius on one asset can turn into a slow whipsaw tax on another. "

        ,
        # SCENE 7: Real-World Friction & Slippage Stress Test
        f"Every strategy metric you see today already deducts a realistic ten basis points per switch leg for estimated spread and slippage — unlike fantasy zero-cost YouTube backtests. Note that taxes, overnight swap fees, and leveraged margin borrowing are excluded on daily ETF data, so real costs can run even higher. "
        f"Real brokerage accounts do not work like that. Every time a rule flashes a signal and flips from cash to stocks or back again, you pay the invisible toll of bid-ask spreads and execution delay. "
        f"So we stress-tested the {data['hero']} rule across {data['switches']} switches under three cost tiers: ideal zero-cost execution, realistic ten basis points per switch, and heavy twenty-five basis points per switch. "
        f"At realistic ten basis points of friction, annual compounding dropped by {drag_1} percentage points compared to the ideal zero-cost backtest. "
        f"Push that friction to twenty-five basis points — which happens fast in volatile crashes or wider-spread ETFs — and the annual drag grows to {drag_2} percentage points per year. "
        f"That might sound tiny for a single afternoon, but compounded silently across fifteen years of switching, even a fraction of a percent eats thousands of real dollars right out of your account — and remember, short-term capital gains taxes in a taxable account would cut even deeper. "

        ,
        # SCENE 8: Parameter Sensitivity Sweep
        f"Before unlocking our final scorecard, there is one more trap to expose: parameter curve-fitting. "
        f"Online educators love showing the exact textbook setting that happened to shine over the last decade. "
        f"But what happens if we nudge those numbers slightly faster or slightly slower? A truly robust idea should hold together across a neighborhood of reasonable settings, not fall off a cliff the moment you change one digit. "
        f"{' '.join(p_lines)} "
        f"Between the faster and slower variations alone, the gap in net annual growth rate was {p_spread} percentage points. "
        f"A tight spread suggests a stable underlying behavior — while a wide spread warns that small tweaks can radically swing your long-term outcome depending on which market decade you happen to live through. "

        ,
        # SCENE 9: Final Climax & Scorecard Reveal
        f"Alright — we have walked through the myth, the zero-lookahead rules, the equity tension, the worst drawdowns, the calendar-year extremes, the three-market cross-test, real-world friction, and parameter sensitivity. "
        f"Now it is finally time to unlock the ten-thousand-dollar scorecard on {data['label']} and settle the bet. "
        f"Simple Buy and Hold turned ten thousand dollars into {data['bh_final']:,} dollars — compounding at {data['bh_cagr']} percent per year with a {data['bh_dd']} percent max drawdown and a {data['bh_sharpe']} Sharpe ratio. "
        f"The {data['hero']} rule turned that exact same ten thousand dollars into {data['st_final']:,} dollars — compounding at {data['st_cagr']} percent per year with a {data['st_dd']} percent max drawdown and a {data['st_sharpe']} Sharpe ratio across {data['switches']} switches. "
        f"{gap_note} "
        f"So on raw ending dollars, the winner is {better_ret}. "
        f"Here is the honest takeaway you can actually use tomorrow: no popular indicator is a shortcut to easy wealth. "
        f"If a rule cuts your stress enough to stop you from panic-selling at the bottom, that lower drawdown has real human value — even when it trails Buy and Hold on paper. "
        f"Just make sure you never trust a single screenshot. Demand full-cycle backtests, realistic fees, and cross-market proof before putting a dollar at risk. "
        f"Subscribe to Real Data Trading for the next viral trading strategy put through this exact institutional stress test."
    ]


def build_script(data: dict) -> str:
    return " ".join(build_scenes(data))


def build_description(data: dict) -> str:
    return (
        f"We stress-tested {data['hero']} on {data['years']} years of real {data['label']} "
        f"data with strict zero-lookahead execution, a 3-market cross-test, realistic {data['base_fee_bps']} bps friction per switch leg, and parameter sweeps.\n\n"
        f"Exact Rules:\n• Entry: {data['entry']}\n• Exit: {data['exit']}\n• Execution: Signal on close applies to next day return (shift 1)\n"
        f"• Base Cost Model: {data['base_fee_bps']} bps (0.10%) per switch leg for estimated spread & slippage (taxes, overnight swaps & margin borrowing excluded on daily ETF data).\n\n"
        f"Watch until Chapter 9 for the full $10,000 net scorecard and winner reveal!\n\n"
        f"Data source: Yahoo Finance ({', '.join(c['ticker'] for c in data['cross_results'])}). Educational backtest only — not financial advice.\n\n{DISCLAIMER}"
    )


def render_thumbnail(data: dict, out_png: Path) -> None:
    """
    Thumbnail v3 — Designed directly to fix the Dec 30 VidIQ 27/100 audit:
    - Calm dark desaturated background (no harsh neon grid clutter)
    - ONE dominant focal chart + bold directional arrow pointing straight to '?' / crash point
    - Max 2–4 punchy words, high stakes warning color ONLY on the focal zone
    - Zero human avatars, zero exact ending $ spoilers
    """
    img = Image.new("RGB", (W, H), (10, 14, 22))
    d = ImageDraw.Draw(img)

    # Subtle calm radial-style spotlight behind the focal '?' zone on the right
    cx_spot, cy_spot = 955, 375
    for rad, col in [(360, (14, 20, 32)), (270, (20, 26, 40)), (185, (32, 26, 32)), (115, (48, 28, 30))]:
        d.ellipse([cx_spot - rad, cy_spot - rad, cx_spot + rad, cy_spot + rad], fill=col)

    # Soft muted horizontal reference lines only (minimal clutter)
    for y_line in [180, 340, 500, 620]:
        d.line([(60, y_line), (W - 60, y_line)], fill=(26, 33, 46), width=1)

    # Left side: CLEAN 2–4 punchy words + single calm curiosity badge
    d.text((68, 86), data["hero"], fill=WHITE, font=load_font(78, True))
    d.text((72, 188), data["short_cta"], fill=GOLD, font=load_font(62, True))
    d.text((72, 282), f"{data['years']:.0f}Y REAL TEST", fill=MUTED, font=load_font(30, True))

    # Dominant focal chart: real curve up to 68%, sweeping into a clean '?' mystery zone
    bh = data["bh_curve"]
    cutoff = max(12, int(len(bh) * 0.68))
    max_val = max(bh[:cutoff]) * 1.12
    min_val = min(bh[:cutoff]) * 0.90
    x0, y0, cw, ch = 68, 380, 740, 270
    pts = [
        (x0 + (i / (cutoff - 1)) * cw, y0 + ch - ((bh[i] - min_val) / max(1.0, max_val - min_val)) * ch)
        for i in range(cutoff)
    ]
    d.line(pts, fill=(40, 145, 115), width=18)
    d.line(pts, fill=(100, 235, 185), width=7)

    # Single dominant focal circle on the right ('?' mystery / danger stakes)
    px_end, py_end = pts[-1]
    d.ellipse([cx_spot - 120, cy_spot - 120, cx_spot + 120, cy_spot + 120], fill=(24, 18, 22), outline=RED, width=8)
    d.text((cx_spot - 42, cy_spot - 84), "?", fill=GOLD, font=load_font(138, True))

    # Single crisp stakes label directly under the focal circle
    d.text((cx_spot - 88, cy_spot + 140), f"{data['bh_dd']}% CRASH", fill=RED, font=load_font(32, True))

    # BOLD DIRECTIONAL ARROW (directly fixes VidIQ -12 pts eye-guidance deduction!)
    ax0, ay0 = int(px_end + 12), int(py_end - 8)
    ax1, ay1 = cx_spot - 134, cy_spot + 12
    d.line([(ax0, ay0), (ax1, ay1)], fill=GOLD, width=14)
    # Arrowhead pointing right into the focal circle
    d.polygon([(ax1 + 26, ay1 - 4), (ax1 - 22, ay1 - 28), (ax1 - 14, ay1 + 30)], fill=GOLD)

    img.save(str(out_png), format="PNG", optimize=True)


async def synth_tts(text: str, voice: str, out_mp3: Path) -> None:
    """Retry edge-tts with exponential backoff and voice fallback to survive close code 1006 throttling."""
    import edge_tts
    if "Ava" in voice or "Jenny" in voice or "Aria" in voice:
        fallbacks = [voice, "en-US-AvaNeural", "en-US-JennyNeural", "en-US-AriaNeural"]
    else:
        fallbacks = [voice, "en-US-AndrewNeural", "en-US-GuyNeural", "en-US-ChristopherNeural"]
    voice_plan = list(dict.fromkeys(fallbacks))
    delays = [2, 4, 8, 12, 18]
    last_err: Exception | None = None
    for attempt in range(5):
        v = voice_plan[min(attempt, len(voice_plan) - 1)]
        try:
            if out_mp3.exists():
                out_mp3.unlink()
            await edge_tts.Communicate(text=text, voice=v, rate="+2%").save(str(out_mp3))
            if out_mp3.exists() and out_mp3.stat().st_size > 1000:
                return
            raise RuntimeError(f"Empty TTS output for {out_mp3.name} ({v})")
        except Exception as exc:
            last_err = exc
            wait = delays[attempt]
            print(f"      [TTS retry {attempt+1}/5] voice={v} failed ({type(exc).__name__}); retrying in {wait}s...")
            await asyncio.sleep(wait)
    raise RuntimeError(f"TTS failed after 5 attempts for {out_mp3.name}: {last_err}")


async def synth_scenes_audio(scenes: list[str], voice: str, out_mp3: Path) -> list[float]:
    """Synthesize each scene separately, measure exact duration via ffprobe, and concat cleanly (0ms scene drift)."""
    seg_paths: list[Path] = []
    durations: list[float] = []
    for i, text in enumerate(scenes):
        seg = OUT_DIR / f"_scene_{i}.mp3"
        await synth_tts(text, voice, seg)
        seg_paths.append(seg)
        durations.append(get_duration(seg))
        if i < len(scenes) - 1:
            await asyncio.sleep(1.5)
    list_file = OUT_DIR / "_concat_list.txt"
    list_file.write_text("\n".join(f"file '{sp.resolve()}'" for sp in seg_paths), encoding="utf-8")
    subprocess.check_call([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file),
        "-c:a", "libmp3lame", "-q:a", "2", str(out_mp3),
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return durations


def get_duration(media_path: Path) -> float:
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(media_path)], text=True).strip())


def draw_chrome(d: ImageDraw.ImageDraw, t: float, prog: float, chapter: str, data: dict, fonts: dict) -> None:
    ox, oy = int(t * 22) % 64, int(t * 10) % 64
    for gx in range(-64, W + 64, 64):
        d.line([(gx + ox, 0), (gx + ox, H)], fill=(14, 21, 36), width=1)
    for gy in range(-64, H + 64, 64):
        d.line([(0, gy + oy), (W, gy + oy)], fill=(14, 21, 36), width=1)
    for px, py, spd, r in PARTICLES:
        cx, cy = int((px + t * spd) % W), int((py - t * spd * 0.4) % H)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(28, 56, 86))

    d.rounded_rectangle([36, 22, W - 36, 98], radius=14, fill=PANEL, outline=GRID, width=2)
    d.ellipse([54, 51, 70, 67], fill=GREEN if pulse(t, 4.5) > 0.35 else (18, 90, 58))
    d.text((84, 36), f"RDT  •  {data['ticker']}  •  {chapter}", fill=CYAN, font=fonts["tag"])
    d.text((W - 240, 36), f"{int(prog * 100):02d}% COMPLETE", fill=GOLD, font=fonts["tag"])
    d.rectangle([36, H - 28, W - 36, H - 18], fill=GRID)
    fill_x = 36 + int((W - 72) * prog)
    d.rectangle([36, H - 28, fill_x, H - 18], fill=CYAN)
    d.ellipse([fill_x - 7, H - 30, fill_x + 7, H - 16], fill=GOLD)
    d.text((36, H - 54), f"Zero-Lookahead Deep Backtest  •  Yahoo Finance  •  Educational Only", fill=MUTED, font=fonts["sm"])


def draw_radar_dot(d: ImageDraw.ImageDraw, x: float, y: float, col: tuple, t: float, phase: float = 0.0) -> None:
    p = (t * 1.4 + phase) % 1.0
    rad = 8 + int(p * 22)
    d.ellipse([x - rad, y - rad, x + rad, y + rad], outline=col, width=2)
    d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=col)


def render_video(data: dict, audio_path: Path, out_mp4: Path, scene_durations: list[float] | None = None) -> None:
    duration = get_duration(audio_path)
    total_frames = max(1, int(math.ceil(duration * FPS)))
    # Compute exact cumulative scene start times from per-scene audio (0ms drift!)
    if scene_durations and len(scene_durations) == 9:
        scene_durs = scene_durations
        total_sd = sum(scene_durs)
        # Scale trivially only if concat rounding differs by >0.05s
        if total_sd > 0.1:
            scene_durs = [d * (duration / total_sd) for d in scene_durs]
    else:
        default_fracs = [0.08, 0.08, 0.14, 0.12, 0.13, 0.13, 0.11, 0.065, 0.145]
        scene_durs = [f * duration for f in default_fracs]
    scene_starts = []
    acc = 0.0
    for d_s in scene_durs:
        scene_starts.append(acc)
        acc += d_s

    def get_scene(t_sec: float) -> tuple[int, float, float]:
        for idx_sc in range(8, -1, -1):
            if t_sec >= scene_starts[idx_sc]:
                local_t = t_sec - scene_starts[idx_sc]
                return idx_sc, local_t, max(0.1, scene_durs[idx_sc])
        return 0, t_sec, max(0.1, scene_durs[0])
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

            scene_idx, local_t, sc_dur = get_scene(t)
            if scene_idx == 0:
                # SCENE 1: Open-Loop Myth Hook (SNAPPY 0.45s snap-in, zero lag!)
                e_in = ease_out_cubic(local_t / 0.45)
                sl, sr = int((1.0 - e_in) * -90), int((1.0 - e_in) * 90)
                draw_chrome(d, t, prog, "1/9  THE MYTH", data, fonts)
                d.text((64, 128), f"{data['hero']} — {data['years']}Y DEEP TEST", fill=GOLD, font=fonts["h2"])
                d.rounded_rectangle([64 + sl, 206, 616 + sl, 476], radius=22, fill=PANEL, outline=CYAN, width=3)
                d.text((98 + sl, 240), "BUY & HOLD  (START)", fill=CYAN, font=fonts["card_lbl"])
                d.text((98 + sl, 294), "$10,000 → $???", fill=WHITE, font=fonts["h1"])
                d.text((98 + sl, 392), f"Full {data['years']}Y real {data['ticker']} close prices", fill=MUTED, font=fonts["sub"])
                d.rounded_rectangle([664 + sr, 206, W - 64 + sr, 476], radius=22, fill=PANEL, outline=GOLD, width=3)
                d.text((698 + sr, 240), f"{data['hero']}  (START)", fill=GOLD, font=fonts["card_lbl"])
                d.text((698 + sr, 294), "$10,000 → $???", fill=WHITE, font=fonts["h1"])
                d.text((698 + sr, 392), "3 Markets • Fees • Parameter Sweep", fill=MUTED, font=fonts["sub"])
                vs_r = 34 + int(pulse(t, 5.0) * 8)
                d.ellipse([640 - vs_r, 341 - vs_r, 640 + vs_r, 341 + vs_r], fill=(18, 26, 44), outline=GOLD, width=4)
                d.text((619, 326), "VS", fill=WHITE, font=fonts["tag"])
                scan_x = 64 + int((t * 260) % (W - 220))
                d.rounded_rectangle([64, 512, W - 64, 622], radius=16, fill=(22, 18, 12), outline=GOLD, width=2)
                d.rectangle([scan_x, 516, scan_x + 80, 618], fill=(42, 34, 18))
                d.text((98, 548), "FINAL $10,000 SCORECARD LOCKED UNTIL CHAPTER 9", fill=GOLD, font=fonts["sub"])

            elif scene_idx == 1:
                # SCENE 2: Exact Rules (SNAPPY 0.0s / 0.45s / 0.9s stagger!)
                draw_chrome(d, t, prog, "2/9  EXACT RULES", data, fonts)
                cards = [
                    ("1. ENTRY RULE", data["entry"], GREEN, 130, 0.0),
                    ("2. EXIT RULE", data["exit"], RED, 306, 0.45),
                    ("3. ZERO-LOOKAHEAD EXECUTION", "Signal at close → applied to next day return (shift 1).", CYAN, 482, 0.90),
                ]
                for idx_c, (heading, body, col, y0, delay_s) in enumerate(cards):
                    cp = ease_out_cubic((local_t - delay_s) / 0.35)
                    if cp <= 0.01:
                        continue
                    ox = int((1.0 - cp) * 140)
                    d.rounded_rectangle([64 + ox, y0, W - 64 + ox, y0 + 138], radius=18, fill=PANEL, outline=col, width=3)
                    d.text((98 + ox, y0 + 22), heading, fill=col, font=fonts["card_lbl"])
                    d.text((98 + ox, y0 + 66), body[:76], fill=WHITE, font=fonts["sub"])
                    if idx_c < 2 and local_t > delay_s + 0.25:
                        ay = y0 + 140 + int(pulse(t, 6.0) * 12)
                        d.polygon([(632, ay), (648, ay), (640, ay + 12)], fill=GOLD)

            elif scene_idx == 2:
                # SCENE 3: Equity Race (SNAPPY 6.0s race draw, live pulsing tension after!)
                draw_chrome(d, t, prog, "3/9  MID-RACE TENSION", data, fonts)
                cx0, cy0, cw, ch = 56, 132, 810, 504
                d.rounded_rectangle([36, 118, 888, 650], radius=18, fill=PANEL, outline=GRID, width=2)
                for k in range(5):
                    gy = cy0 + int(ch * k / 4)
                    d.line([(cx0, gy), (cx0 + cw, gy)], fill=GRID, width=1)
                dn = max(2, min(cutoff, int(ease_out_cubic(local_t / 6.0) * cutoff)))
                bh_pts = [(cx0 + (i / (len(bh) - 1)) * cw, cy0 + ch - ((bh[i] - min_eq) / max(1.0, max_eq - min_eq)) * (ch - 30) - 10) for i in range(dn)]
                st_pts = [(cx0 + (i / (len(st) - 1)) * cw, cy0 + ch - ((st[i] - min_eq) / max(1.0, max_eq - min_eq)) * (ch - 30) - 10) for i in range(dn)]
                d.line([(bh_pts[-1][0], cy0), (bh_pts[-1][0], cy0 + ch)], fill=(45, 70, 96), width=2)
                d.line(bh_pts, fill=CYAN, width=4)
                d.line(st_pts, fill=GREEN, width=4)
                draw_radar_dot(d, bh_pts[-1][0], bh_pts[-1][1], CYAN, t, 0.0)
                draw_radar_dot(d, st_pts[-1][0], st_pts[-1][1], GREEN, t, 0.5)
                split_x = int(cx0 + (cutoff / (len(bh) - 1)) * cw)
                d.rounded_rectangle([split_x + 6, cy0 + 28, cx0 + cw - 8, cy0 + ch - 12], radius=14, fill=(18, 24, 38), outline=GOLD, width=3 + (2 if pulse(t, 4.0) > 0.5 else 0))
                d.text((split_x + 68, cy0 + 185 + int(math.sin(t * 4.0) * 6)), "?", fill=GOLD, font=fonts["huge"])
                d.text((split_x + 26, cy0 + 298), "FINISH IN CH. 9", fill=WHITE, font=fonts["tag"])
                d.rounded_rectangle([910, 118, W - 36, 374], radius=18, fill=PANEL, outline=CYAN, width=2)
                d.text((936, 144), "BUY & HOLD", fill=CYAN, font=fonts["card_lbl"])
                d.text((936, 186), f"${int(bh[dn - 1]):,}", fill=WHITE, font=fonts["big"])
                d.text((936, 266), "Time in: 100%", fill=MUTED, font=fonts["sub"])
                d.text((936, 308), "Final: LOCKED (Ch. 9)", fill=GOLD, font=fonts["sm"])
                d.rounded_rectangle([910, 394, W - 36, 650], radius=18, fill=PANEL, outline=GREEN, width=2)
                d.text((936, 420), data["hero"], fill=GREEN, font=fonts["card_lbl"])
                d.text((936, 462), f"${int(st[dn - 1]):,}", fill=WHITE, font=fonts["big"])
                d.text((936, 542), f"Time in: {data['time_in']}%", fill=MUTED, font=fonts["sub"])
                d.text((936, 584), f"Switches: {data['switches']} total", fill=GOLD, font=fonts["sm"])

            elif scene_idx == 3:
                # SCENE 4: Drawdown Pain (SNAPPY 5.5s crash draw!)
                draw_chrome(d, t, prog, "4/9  PAIN TEST (DRAWDOWN)", data, fonts)
                cx0, cy0, cw, ch = 56, 140, W - 112, 420
                d.rounded_rectangle([36, 118, W - 36, 650], radius=18, fill=PANEL, outline=RED, width=2)
                d.line([(cx0, cy0), (cx0 + cw, cy0)], fill=WHITE, width=2)
                for k in range(1, 5):
                    gy = cy0 + int(ch * k / 4)
                    d.line([(cx0, gy), (cx0 + cw, gy)], fill=GRID, width=1)
                    d.text((cx0 + 6, gy - 22), f"{round(min_dd * k / 4, 0):.0f}%", fill=MUTED, font=fonts["sm"])
                dn = max(2, int(ease_out_cubic(local_t / 5.5) * len(bh_dd)))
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

            elif scene_idx == 4:
                # SCENE 5: Year-by-Year Bars (SNAPPY 3.2s wave across!)
                draw_chrome(d, t, prog, "5/9  CRASH vs MELT-UP YEARS", data, fonts)
                d.rounded_rectangle([36, 118, W - 36, 650], radius=18, fill=PANEL, outline=GRID, width=2)
                yrs, ab, ast = data["years_labels"], data["annual_bh"], data["annual_st"]
                n = len(yrs)
                max_abs = max(max(abs(v) for v in ab), max(abs(v) for v in ast), 10.0) * 1.15
                mid_y, bar_h_max = 395, 200
                d.line([(68, mid_y), (W - 68, mid_y)], fill=WHITE, width=2)
                slot_w = (W - 140) / max(1, n)
                for i in range(n):
                    bp = ease_out_cubic((local_t - i * 0.18) / 0.45)
                    if bp <= 0.01:
                        continue
                    bx, bw = 76 + i * slot_w, max(8, int(slot_w * 0.34))
                    bh_px, st_px = int((ab[i] / max_abs) * bar_h_max * bp), int((ast[i] / max_abs) * bar_h_max * bp)
                    d.rectangle([bx, min(mid_y, mid_y - bh_px), bx + bw, max(mid_y, mid_y - bh_px)], fill=CYAN)
                    d.rectangle([bx + bw + 3, min(mid_y, mid_y - st_px), bx + 2 * bw + 3, max(mid_y, mid_y - st_px)], fill=GREEN if ast[i] >= 0 else RED)
                    d.text((bx, 608), yrs[i][2:], fill=GOLD if yrs[i] in (data["worst_year"], data["best_year"]) else MUTED, font=fonts["sm"])
                d.text((76, 138), f"Worst ({data['worst_year']}): BH {data['worst_bh']}% vs Rule {data['worst_st']}%   |   Best ({data['best_year']}): BH {data['best_bh']}% vs Rule {data['best_st']}%", fill=GOLD, font=fonts["sm"])

            elif scene_idx == 5:
                # SCENE 6: 3-Market Cross-Test (SNAPPY 0.0s / 0.4s / 0.8s snap-in!)
                draw_chrome(d, t, prog, "6/9  3-MARKET CROSS-TEST", data, fonts)
                d.text((64, 128), "DOES THIS RULE WORK ACROSS DIFFERENT MARKETS?", fill=GOLD, font=fonts["h2"])
                for i, cr in enumerate(data["cross_results"]):
                    cp = ease_out_cubic((local_t - i * 0.40) / 0.35)
                    if cp <= 0.01:
                        continue
                    x0 = 64 + i * 392
                    oy = int((1.0 - cp) * 70)
                    col = GREEN if cr["beat_ret"] else RED
                    d.rounded_rectangle([x0, 206 + oy, x0 + 368, 560 + oy], radius=20, fill=PANEL, outline=col, width=3)
                    if cr.get("is_primary"):
                        d.rounded_rectangle([x0, 206 + oy, x0 + 368, 560 + oy], radius=20, fill=(22, 18, 12), outline=GOLD, width=3)
                        d.text((x0 + 28, 232 + oy), f"{cr['ticker']} (MAIN)", fill=GOLD, font=fonts["h2"])
                        d.text((x0 + 145, 315 + oy), "?", fill=GOLD, font=fonts["huge"])
                        d.text((x0 + 28, 450 + oy), "LOCKED UNTIL CH. 9", fill=WHITE, font=fonts["card_lbl"])
                        d.text((x0 + 28, 495 + oy), "No spoilers before scorecard", fill=MUTED, font=fonts["sm"])
                    else:
                        d.text((x0 + 28, 232 + oy), cr["ticker"], fill=WHITE, font=fonts["h1"])
                        d.text((x0 + 28, 320 + oy), f"BH CAGR: {cr['bh_cagr']}%", fill=CYAN, font=fonts["sub"])
                        d.text((x0 + 28, 364 + oy), f"Rule CAGR: {cr['st_cagr']}%", fill=col, font=fonts["sub"])
                        d.text((x0 + 28, 420 + oy), f"Max DD: {cr['bh_dd']}% → {cr['st_dd']}%", fill=MUTED, font=fonts["sm"])
                        d.text((x0 + 28, 464 + oy), f"Switches: {cr['switches']}", fill=MUTED, font=fonts["sm"])
                        d.text((x0 + 28, 506 + oy), "BEAT BH" if cr["beat_ret"] else "LAGGED BH", fill=col, font=fonts["card_lbl"])

            elif scene_idx == 6:
                # SCENE 7: Fee / Slippage Friction Stress Test (SNAPPY 0.0s / 0.45s / 0.9s!)
                draw_chrome(d, t, prog, "7/9  REAL FEE & SLIPPAGE DRAG", data, fonts)
                d.text((64, 128), f"HOW {data['switches']} SWITCHES ERODE RETURNS", fill=GOLD, font=fonts["h2"])
                max_c = max(max(f["cagr"] for f in data["fee_results"]), 1.0) * 1.25
                for i, fr in enumerate(data["fee_results"]):
                    bp = ease_out_cubic((local_t - i * 0.45) / 0.55)
                    if bp <= 0.01:
                        continue
                    y0 = 214 + i * 138
                    bar_w = max(40, int(max(0.0, fr["cagr"]) / max_c * 520 * bp))
                    col = [GREEN, GOLD, RED][i]
                    d.rounded_rectangle([64, y0, W - 64, y0 + 108], radius=16, fill=PANEL, outline=col, width=2)
                    d.text((92, y0 + 34), fr["label"], fill=WHITE, font=fonts["sub"])
                    d.rectangle([390, y0 + 30, 390 + bar_w, y0 + 78], fill=col)
                    d.text((406 + bar_w, y0 + 38), f"{fr['cagr']}%  (Sh {fr['sharpe']})", fill=WHITE, font=fonts["sm"])

            elif scene_idx == 7:
                # SCENE 8: Parameter Sensitivity Sweep (SNAPPY 0.0s / 0.4s / 0.8s!)
                draw_chrome(d, t, prog, "8/9  PARAMETER SENSITIVITY", data, fonts)
                d.text((64, 128), "LUCKY SETTING OR REAL EDGE?", fill=GOLD, font=fonts["h2"])
                for i, pr in enumerate(data["param_results"]):
                    cp = ease_out_cubic((local_t - i * 0.40) / 0.35)
                    if cp <= 0.01:
                        continue
                    x0 = 64 + i * 392
                    oy = int((1.0 - cp) * 70)
                    is_def = pr.get("is_default", i == 1)
                    col = GOLD if is_def else CYAN
                    d.rounded_rectangle([x0, 212 + oy, x0 + 368, 560 + oy], radius=20, fill=(22, 18, 12) if is_def else PANEL, outline=col, width=4 if is_def else 2)
                    d.text((x0 + 26, 240 + oy), pr["label"], fill=col, font=fonts["tag"])
                    if is_def:
                        d.text((x0 + 145, 305 + oy), "?", fill=GOLD, font=fonts["huge"])
                        d.text((x0 + 26, 448 + oy), "LOCKED UNTIL CH. 9", fill=WHITE, font=fonts["card_lbl"])
                        d.text((x0 + 26, 495 + oy), "No pre-reveal spoilers", fill=MUTED, font=fonts["sm"])
                    else:
                        d.text((x0 + 26, 314 + oy), f"{pr['cagr']}% CAGR", fill=WHITE, font=fonts["h2"])
                        d.text((x0 + 26, 404 + oy), f"Max DD: {pr['dd']}%", fill=RED, font=fonts["sub"])
                        d.text((x0 + 26, 452 + oy), f"Sharpe: {pr['sharpe']}", fill=GREEN, font=fonts["sub"])
                        d.text((x0 + 26, 500 + oy), f"Switches: {pr['switches']}", fill=MUTED, font=fonts["sm"])

            else:
                # SCENE 9: Final Climax & Scorecard Reveal (0ms drift, SNAPPY 0.35s row cascade, Winner at 2.6s!)
                draw_chrome(d, t, prog, "9/9  FINAL REVEAL & SCORECARD", data, fonts)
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
                    rp = ease_out_cubic((local_t - idx_r * 0.35) / 0.30)
                    if rp <= 0.01:
                        continue
                    rx = int((1.0 - rp) * 60)
                    ry = 204 + idx_r * 54
                    d.line([(96, ry - 8), (W - 96, ry - 8)], fill=GRID, width=1)
                    d.text((108 + rx, ry), k_txt, fill=WHITE, font=fonts["sub"])
                    d.text((540 + rx, ry), b_txt, fill=CYAN, font=fonts["sub"])
                    d.text((870 + rx, ry), s_txt, fill=GREEN, font=fonts["sub"])
                if local_t > 2.6:
                    winner = "BUY & HOLD" if data["bh_final"] >= data["st_final"] else data["hero"]
                    d.rounded_rectangle([64, 560, W - 64, 646], radius=16, fill=(14, 28, 22), outline=GOLD, width=2 + (3 if pulse(t, 6.0) > 0.5 else 0))
                    d.text((98, 588), f"DOLLAR WINNER: {winner}   •   SUBSCRIBE FOR DAILY DEEP TESTS", fill=GOLD, font=fonts["sub"])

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

    print(f"[1/5] Fetching 15Y multi-market data: {cfg['ticker']} ({cfg['id']}) | Voice: {voice}")
    data = fetch_backtest(cfg)
    print(f"      BH=${data['bh_final']:,} ({data['bh_cagr']}%) | {data['hero']}=${data['st_final']:,} ({data['st_cagr']}%)")

    scenes = build_scenes(data)
    audio_path = OUT_DIR / "voice.mp3"
    print(f"[2/5] Synthesizing 9 audio-locked scenes ({sum(len(s.split()) for s in scenes)} words)...")
    scene_durations = asyncio.run(synth_scenes_audio(scenes, voice, audio_path))
    print(f"      Exact scene durations (s): {[round(x, 1) for x in scene_durations]}")

    safe_title = "".join(ch for ch in title if ch.isalnum() or ch in (" ", "-", "_")).strip() or f"{cfg['id']}_video"
    mp4_path = OUT_DIR / f"{safe_title}.mp4"
    thumb_path = OUT_DIR / "thumbnail.png"

    print(f"[3/5] Rendering snappy 0ms-sync animated MP4 -> {mp4_path.name}")
    render_video(data, audio_path, mp4_path, scene_durations=scene_durations)
    print(f"      Rendered {mp4_path.stat().st_size / (1024 * 1024):.2f} MB OK")

    print(f"[4/5] Rendering Thumbnail v3 -> {thumb_path.name}")
    render_thumbnail(data, thumb_path)

    meta = {
        "title": title, "description": build_description(data), "filename": mp4_path.name,
        "mp4_path": str(mp4_path), "thumb_path": str(thumb_path), "thumb_filename": thumb_path.name,
        "ticker": cfg["ticker"], "strategy_id": cfg["id"], "voice_tag": voice_tag, "tags": data["tags"],
    }
    meta_path = OUT_DIR / "metadata.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[5/5] Saved metadata -> {meta_path}")


if __name__ == "__main__":
    main()
