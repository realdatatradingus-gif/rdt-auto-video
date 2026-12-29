#!/usr/bin/env python3
"""
Real Data Trading — Zero-Touch Cloud Video + Thumbnail Pipeline
(GitHub Actions -> Release MP4 + Thumbnail PNG -> Make.com -> YouTube Public + Set Thumbnail)
- Pulls real historical market data via yfinance (GLD, SPY, QQQ, TQQQ, EURUSD=X)
- Computes verified 200-SMA crossover vs Buy & Hold backtest metrics
- Generates crisp US-English neural voiceover (alternates Male / Female daily)
- Renders Quant-Lab Pro animated 1280x720 18fps H.264 CRF 23 MP4 (zero static slides!)
- Renders matching high-CTR 1280x720 PNG custom thumbnail (no avatars, no clutter!)
- Writes out/metadata.json for the workflow to attach MP4 + PNG to a GitHub Release & POST to Make.com.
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

TICKER_ROTATION = [
    ("GLD", "Gold (GLD)", "GOLD (GLD)", "Does the 200-Day Moving Average Beat Gold Buy & Hold?"),
    ("SPY", "S&P 500 (SPY)", "S&P 500", "200-Day Moving Average vs Buy & Hold on S&P 500"),
    ("QQQ", "Nasdaq-100 (QQQ)", "NASDAQ-100", "What Actually Happens When You Time QQQ with the 200-SMA?"),
    ("TQQQ", "3x Nasdaq (TQQQ)", "3X TQQQ", "TQQQ vs QQQ: What a 200-Day Filter Changes"),
    ("EURUSD=X", "EUR/USD", "EUR/USD", "Does Trend Following Still Work on EUR/USD?"),
]

VOICES = [
    ("en-US-AndrewNeural", "RoundA_Male"),
    ("en-US-AvaNeural", "RoundB_Female"),
]

W, H, FPS = 1280, 720, 18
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


def fetch_backtest(ticker: str, years: int = 10) -> dict:
    end = dt.date.today()
    start = end - dt.timedelta(days=365 * years)
    df = yf.download(ticker, start=str(start), end=str(end), progress=False, auto_adjust=True)
    if df.empty or len(df) < 300:
        raise RuntimeError(f"Insufficient market data returned for {ticker}")
    close = df["Close"]
    if isinstance(close, pd.DataFrame):
        close = close.iloc[:, 0]
    close = close.dropna()
    rets = close.pct_change().fillna(0.0)
    sma200 = close.rolling(200).mean()
    sig = (close > sma200).shift(1).fillna(0.0)

    bh_eq = (1.0 + rets).cumprod()
    st_eq = (1.0 + rets * sig).cumprod()
    n_years = max(1.0, len(close) / 252.0)

    def stats(eq: pd.Series) -> tuple[float, float, float]:
        final = float(eq.iloc[-1])
        cagr = (final ** (1.0 / n_years) - 1.0) * 100.0
        peak = eq.cummax()
        dd = ((eq / peak) - 1.0).min() * 100.0
        return final, cagr, float(dd)

    bh_final, bh_cagr, bh_dd = stats(bh_eq)
    st_final, st_cagr, st_dd = stats(st_eq)
    switches = int((sig.diff().abs() > 0).sum())
    time_in = float(sig.mean() * 100.0)

    idx = np.linspace(0, len(close) - 1, 160).astype(int)
    dates = [close.index[i].strftime("%Y") for i in idx]
    return {
        "ticker": ticker,
        "years": round(n_years, 1),
        "bh_final": round(bh_final * 10000),
        "bh_cagr": round(bh_cagr, 1),
        "bh_dd": round(bh_dd, 1),
        "st_final": round(st_final * 10000),
        "st_cagr": round(st_cagr, 1),
        "st_dd": round(st_dd, 1),
        "switches": switches,
        "time_in": round(time_in, 1),
        "bh_curve": [float(bh_eq.iloc[i]) * 10000 for i in idx],
        "st_curve": [float(st_eq.iloc[i]) * 10000 for i in idx],
        "years_axis": dates,
    }


def build_script(label: str, data: dict) -> str:
    better_ret = "Buy and Hold" if data["bh_final"] >= data["st_final"] else "the 200-Day Moving Average filter"
    return (
        f"Here is what ten thousand dollars actually turned into on {label} over the past {data['years']} years, "
        f"comparing Buy and Hold against the classic 200-day moving average rule. "
        f"No opinions, just real historical close-price data. "
        f"This video is for educational and research purposes only, not financial advice. "
        f"First, simple Buy and Hold turned ten thousand dollars into {data['bh_final']:,} dollars. "
        f"That equals {data['bh_cagr']} percent per year, with a painful maximum drawdown of {data['bh_dd']} percent. "
        f"Now compare the 200-day moving average filter. It stays invested when price closes above its 200-day average "
        f"and moves to cash when it drops below. Over the same period, it turned ten thousand dollars into "
        f"{data['st_final']:,} dollars, compounding at {data['st_cagr']} percent per year. "
        f"Its worst drawdown was {data['st_dd']} percent, and it spent {data['time_in']} percent of days in the market, "
        f"requiring {data['switches']} total switches between market and cash. "
        f"Notice the real tradeoff: {better_ret} finished with the higher dollar total, while the 200-day rule "
        f"trades upside exposure for protection during deep bear markets. "
        f"Subscribe to Real Data Trading for more zero-hype backtests built on real historical numbers."
    )


def build_description(label: str, data: dict) -> str:
    return (
        f"Real historical {data['years']}-year backtest on {label} ({data['ticker']}): "
        f"Buy & Hold vs the 200-Day Moving Average filter.\n\n"
        f"Key Results ($10,000 Starting Capital):\n"
        f"• Buy & Hold: ${data['bh_final']:,} | CAGR {data['bh_cagr']}% | Max Drawdown {data['bh_dd']}%\n"
        f"• 200-SMA Filter: ${data['st_final']:,} | CAGR {data['st_cagr']}% | Max Drawdown {data['st_dd']}% "
        f"| {data['time_in']}% time in market | {data['switches']} switches\n\n"
        f"Data source: Yahoo Finance ({data['ticker']}). Educational backtest only — not financial advice.\n\n"
        f"{DISCLAIMER}"
    )


def render_thumbnail(data: dict, short_label: str, out_png: Path) -> None:
    """High-CTR 1280x720 Quant-Lab Pro thumbnail — clean, bold, zero avatars."""
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    for gx in range(0, W, 64):
        d.line([(gx, 0), (gx, H)], fill=(15, 22, 36), width=1)
    for gy in range(0, H, 64):
        d.line([(0, gy), (W, gy)], fill=(15, 22, 36), width=1)

    d.rectangle([0, 0, 14, H], fill=GOLD)

    f_pill = load_font(30, True)
    pill_text = f"{int(round(data['years']))}Y REAL DATA"
    d.rounded_rectangle([W - 320, 44, W - 48, 112], radius=34, fill=PANEL, outline=CYAN, width=3)
    d.text((W - 294, 60), pill_text, fill=CYAN, font=f_pill)

    f_hero = load_font(112, True)
    f_sub = load_font(66, True)
    d.text((64, 52), short_label, fill=WHITE, font=f_hero)
    d.text((68, 184), "200-SMA TEST", fill=GOLD, font=f_sub)

    f_kpi_lbl = load_font(22, True)
    f_kpi = load_font(44, True)
    d.rounded_rectangle([64, 286, 368, 396], radius=16, fill=PANEL, outline=CYAN, width=3)
    d.text((88, 300), "BUY & HOLD", fill=CYAN, font=f_kpi_lbl)
    d.text((88, 330), f"${data['bh_final']:,}", fill=WHITE, font=f_kpi)

    d.rounded_rectangle([388, 286, 692, 396], radius=16, fill=PANEL, outline=GREEN, width=3)
    d.text((412, 300), "200-SMA RULE", fill=GREEN, font=f_kpi_lbl)
    d.text((412, 330), f"${data['st_final']:,}", fill=WHITE, font=f_kpi)

    bh = data["bh_curve"]
    st = data["st_curve"]
    max_val = max(max(bh), max(st)) * 1.08
    min_val = min(min(bh), min(st)) * 0.92
    x0, y0, cw, ch = 64, 428, W - 128, 240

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

    d.ellipse([bh_pts[-1][0] - 11, bh_pts[-1][1] - 11, bh_pts[-1][0] + 11, bh_pts[-1][1] + 11], fill=CYAN)
    d.ellipse([st_pts[-1][0] - 11, st_pts[-1][1] - 11, st_pts[-1][0] + 11, st_pts[-1][1] + 11], fill=GREEN)

    img.save(str(out_png), format="PNG", optimize=True)


async def synth_tts(text: str, voice: str, out_mp3: Path) -> None:
    import edge_tts

    comm = edge_tts.Communicate(text=text, voice=voice, rate="+4%")
    await comm.save(str(out_mp3))


def get_duration(media_path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ],
        text=True,
    ).strip()
    return float(out)


def render_video(data: dict, title: str, label: str, audio_path: Path, out_mp4: Path) -> None:
    duration = get_duration(audio_path)
    total_frames = max(1, int(math.ceil(duration * FPS)))

    f_tag = load_font(22, True)
    f_sub = load_font(24, False)
    f_big = load_font(54, True)
    f_sm = load_font(20, False)
    f_title = load_font(28, True)

    bh = data["bh_curve"]
    st = data["st_curve"]
    max_val = max(max(bh), max(st)) * 1.12
    min_val = min(min(bh), min(st)) * 0.90

    def map_pt(i: int, val: float, x0: int, y0: int, cw: int, ch: int) -> tuple[float, float]:
        x = x0 + (i / (len(bh) - 1)) * cw
        y = y0 + ch - ((val - min_val) / max(1.0, (max_val - min_val))) * ch
        return x, y

    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(audio_path),
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "23",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-ar",
        "48000",
        "-shortest",
        "-movflags",
        "+faststart",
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

            offset = int(t * 22) % 64
            for gx in range(-64, W + 64, 64):
                d.line([(gx + offset, 0), (gx + offset, H)], fill=(15, 22, 36), width=1)
            for gy in range(0, H, 64):
                d.line([(0, gy), (W, gy)], fill=(15, 22, 36), width=1)

            d.rounded_rectangle([40, 28, W - 40, 118], radius=16, fill=PANEL, outline=GRID, width=2)
            d.text((68, 42), f"REAL DATA TRADING  •  {label.upper()}  •  {data['years']}Y BACKTEST", fill=CYAN, font=f_tag)
            d.text((68, 72), title[:62], fill=WHITE, font=f_title)

            cx0, cy0, cw, ch = 56, 152, 820, 470
            d.rounded_rectangle([40, 138, 900, 650], radius=18, fill=PANEL, outline=GRID, width=2)
            for k in range(5):
                gy = cy0 + int(ch * k / 4)
                d.line([(cx0, gy), (cx0 + cw, gy)], fill=GRID, width=1)

            draw_n = max(2, int(min(1.0, prog / 0.85) * len(bh)))
            bh_pts = [map_pt(i, bh[i], cx0, cy0 + 20, cw, ch - 30) for i in range(draw_n)]
            st_pts = [map_pt(i, st[i], cx0, cy0 + 20, cw, ch - 30) for i in range(draw_n)]

            d.line(bh_pts, fill=CYAN, width=4)
            d.line(st_pts, fill=GREEN, width=4)
            d.ellipse([bh_pts[-1][0] - 7, bh_pts[-1][1] - 7, bh_pts[-1][0] + 7, bh_pts[-1][1] + 7], fill=CYAN)
            d.ellipse([st_pts[-1][0] - 7, st_pts[-1][1] - 7, st_pts[-1][0] + 7, st_pts[-1][1] + 7], fill=GREEN)

            d.text((cx0 + 12, cy0 - 2), "■ Buy & Hold", fill=CYAN, font=f_sm)
            d.text((cx0 + 180, cy0 - 2), "■ 200-Day SMA Filter", fill=GREEN, font=f_sm)

            d.rounded_rectangle([922, 138, W - 40, 386], radius=18, fill=PANEL, outline=CYAN, width=2)
            d.text((948, 160), "BUY & HOLD ($10K)", fill=CYAN, font=f_tag)
            live_bh = int(bh[draw_n - 1])
            d.text((948, 200), f"${live_bh:,}", fill=WHITE, font=f_big)
            d.text((948, 282), f"CAGR: {data['bh_cagr']}%", fill=GREEN if data["bh_cagr"] >= 0 else RED, font=f_sub)
            d.text((948, 322), f"Max DD: {data['bh_dd']}%", fill=RED, font=f_sub)

            d.rounded_rectangle([922, 404, W - 40, 650], radius=18, fill=PANEL, outline=GREEN, width=2)
            d.text((948, 426), "200-SMA FILTER ($10K)", fill=GREEN, font=f_tag)
            live_st = int(st[draw_n - 1])
            d.text((948, 466), f"${live_st:,}", fill=WHITE, font=f_big)
            d.text((948, 548), f"CAGR: {data['st_cagr']}%", fill=GREEN if data["st_cagr"] >= 0 else RED, font=f_sub)
            d.text((948, 588), f"Max DD: {data['st_dd']}%  •  {data['switches']} sw", fill=GOLD, font=f_sm)

            d.rectangle([40, H - 36, W - 40, H - 24], fill=GRID)
            d.rectangle([40, H - 36, 40 + int((W - 80) * prog), H - 24], fill=CYAN)
            d.text((40, H - 62), f"Educational Backtest Only  •  Source: Yahoo Finance ({data['ticker']})", fill=MUTED, font=f_sm)

            proc.stdin.write(img.tobytes())
    finally:
        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg failed with exit code {ret}")


def main() -> None:
    day_num = dt.date.today().toordinal()
    ticker, label, short_label, default_title = TICKER_ROTATION[day_num % len(TICKER_ROTATION)]
    title = TOPIC_OVERRIDE if TOPIC_OVERRIDE else default_title
    voice, voice_tag = VOICES[day_num % len(VOICES)]

    print(f"[1/5] Fetching {ticker} market data ({label}) | Voice: {voice} ({voice_tag})")
    data = fetch_backtest(ticker, years=10)
    print(f"      BH=${data['bh_final']:,} ({data['bh_cagr']}%) | SMA200=${data['st_final']:,} ({data['st_cagr']}%)")

    script = build_script(label, data)
    audio_path = OUT_DIR / "voice.mp3"
    print("[2/5] Synthesizing neural US-English voiceover...")
    asyncio.run(synth_tts(script, voice, audio_path))

    safe_title = "".join(ch for ch in title if ch.isalnum() or ch in (" ", "-", "_")).strip()
    mp4_path = OUT_DIR / f"{safe_title}.mp4"
    thumb_path = OUT_DIR / "thumbnail.png"

    print(f"[3/5] Rendering Quant-Lab Pro MP4 -> {mp4_path.name}")
    render_video(data, title, label, audio_path, mp4_path)
    print(f"      Rendered {mp4_path.stat().st_size / (1024 * 1024):.2f} MB OK")

    print(f"[4/5] Rendering high-CTR 1280x720 thumbnail -> {thumb_path.name}")
    render_thumbnail(data, short_label, thumb_path)
    print(f"      Thumbnail {thumb_path.stat().st_size / 1024:.1f} KB OK")

    meta = {
        "title": title,
        "description": build_description(label, data),
        "filename": mp4_path.name,
        "mp4_path": str(mp4_path),
        "thumb_path": str(thumb_path),
        "thumb_filename": thumb_path.name,
        "ticker": ticker,
        "voice_tag": voice_tag,
    }
    meta_path = OUT_DIR / "metadata.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[5/5] Saved metadata -> {meta_path}")


if __name__ == "__main__":
    main()
