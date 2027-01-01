#!/usr/bin/env python3
"""
Real Data Trading — Zero-Touch Daily 9:16 YouTube Short Pipeline
- Pulls real historical market data via yfinance (GLD, SPY, QQQ, TQQQ, EURUSD=X)
- Computes verified 200-SMA crossover vs Buy & Hold backtest metrics
- Generates punchy ~35-48s US-English neural voiceover (alternates Male / Female daily)
- Renders Quant-Lab Pro animated vertical 720x1280 18fps H.264 CRF 23 MP4 (zero static slides!)
- Renders matching 720x1280 vertical thumbnail PNG
- Writes out/short_metadata.json for daily_short.yml to publish Release & POST to Make.com Webhook.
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
    ("GLD", "Gold", "GOLD (GLD)", "Gold 200-SMA vs Buy & Hold: 10Y Real Math #Shorts"),
    ("SPY", "S&P 500", "S&P 500", "Does the 200-Day Rule Beat S&P 500? #Shorts"),
    ("QQQ", "Nasdaq-100", "NASDAQ-100", "Timing QQQ with 200-SMA: Worth It? #Shorts"),
    ("TQQQ", "3x Nasdaq", "3X TQQQ", "TQQQ Buy & Hold vs 200-SMA Crash Filter #Shorts"),
    ("EURUSD=X", "EUR/USD", "EUR/USD", "10 Years of EUR/USD Trend Following #Shorts"),
]

VOICES = [
    ("en-US-AvaNeural", "RoundB_Female"),
    ("en-US-AndrewNeural", "RoundA_Male"),
]

W, H, FPS = 720, 1280, 18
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
        raise RuntimeError(f"Insufficient market data for {ticker}")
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

    idx = np.linspace(0, len(close) - 1, 140).astype(int)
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
    }


def build_short_script(label: str, data: dict) -> str:
    winner = "Buy and Hold" if data["bh_final"] >= data["st_final"] else "the 200-day filter"
    return (
        f"What happened to ten thousand dollars on {label} over {data['years']} years? "
        f"Real Data Trading — zero hype, real math. "
        f"Buy and Hold grew it to {data['bh_final']:,} dollars, "
        f"with a brutal max drawdown of {data['bh_dd']} percent. "
        f"The 200-day moving average rule turned that same ten thousand into {data['st_final']:,} dollars, "
        f"cutting the worst drawdown to {data['st_dd']} percent with {data['switches']} switches. "
        f"{winner} won on raw dollars, but the drawdown difference is the real story. "
        f"Subscribe to Real Data Trading for daily zero-hype backtests!"
    )


def build_description(label: str, data: dict) -> str:
    return (
        f"Quick {data['years']}-year backtest on {label} ({data['ticker']}): "
        f"Buy & Hold vs 200-Day Moving Average ($10,000 start).\n\n"
        f"• Buy & Hold: ${data['bh_final']:,} (Max DD {data['bh_dd']}%)\n"
        f"• 200-SMA Filter: ${data['st_final']:,} (Max DD {data['st_dd']}%, {data['switches']} switches)\n\n"
        f"Source: Yahoo Finance ({data['ticker']}). Educational backtest only — not financial advice.\n"
        f"#Shorts #Backtesting #TradingStrategy #RealDataTrading\n\n"
        f"{DISCLAIMER}"
    )


def render_short_thumbnail(data: dict, short_label: str, out_png: Path) -> None:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for gx in range(0, W, 60):
        d.line([(gx, 0), (gx, H)], fill=(15, 22, 36), width=1)
    for gy in range(0, H, 60):
        d.line([(0, gy), (W, gy)], fill=(15, 22, 36), width=1)

    d.rectangle([0, 0, W, 14], fill=GOLD)
    d.rounded_rectangle([48, 70, 320, 128], radius=29, fill=PANEL, outline=CYAN, width=3)
    d.text((76, 84), f"{int(round(data['years']))}Y REAL DATA", fill=CYAN, font=load_font(26, True))

    d.text((48, 175), short_label, fill=WHITE, font=load_font(86, True))
    d.text((52, 282), "200-SMA TEST", fill=GOLD, font=load_font(56, True))

    d.rounded_rectangle([48, 410, W - 48, 560], radius=20, fill=PANEL, outline=CYAN, width=3)
    d.text((80, 434), "BUY & HOLD ($10K)", fill=CYAN, font=load_font(24, True))
    d.text((80, 474), f"${data['bh_final']:,}", fill=WHITE, font=load_font(56, True))

    d.rounded_rectangle([48, 590, W - 48, 740], radius=20, fill=PANEL, outline=GREEN, width=3)
    d.text((80, 614), "200-SMA RULE ($10K)", fill=GREEN, font=load_font(24, True))
    d.text((80, 654), f"${data['st_final']:,}", fill=WHITE, font=load_font(56, True))

    bh, st = data["bh_curve"], data["st_curve"]
    max_val = max(max(bh), max(st)) * 1.1
    min_val = min(min(bh), min(st)) * 0.9
    x0, y0, cw, ch = 56, 810, W - 112, 360

    def map_pt(i: int, val: float) -> tuple[float, float]:
        x = x0 + (i / (len(bh) - 1)) * cw
        y = y0 + ch - ((val - min_val) / max(1.0, (max_val - min_val))) * ch
        return x, y

    bh_pts = [map_pt(i, bh[i]) for i in range(len(bh))]
    st_pts = [map_pt(i, st[i]) for i in range(len(st))]
    d.line(bh_pts, fill=CYAN, width=8)
    d.line(st_pts, fill=GREEN, width=8)
    img.save(str(out_png), format="PNG", optimize=True)


async def synth_tts(text: str, voice: str, out_mp3: Path) -> None:
    import edge_tts

    comm = edge_tts.Communicate(text=text, voice=voice, rate="+8%")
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


def render_short_video(data: dict, short_label: str, audio_path: Path, out_mp4: Path) -> None:
    duration = get_duration(audio_path)
    total_frames = max(1, int(math.ceil(duration * FPS)))

    f_tag = load_font(22, True)
    f_hero = load_font(62, True)
    f_lbl = load_font(22, True)
    f_big = load_font(52, True)
    f_sm = load_font(20, False)

    bh, st = data["bh_curve"], data["st_curve"]
    max_val = max(max(bh), max(st)) * 1.12
    min_val = min(min(bh), min(st)) * 0.90

    def map_pt(i: int, val: float, x0: int, y0: int, cw: int, ch: int) -> tuple[float, float]:
        x = x0 + (i / (len(bh) - 1)) * cw
        y = y0 + ch - ((val - min_val) / max(1.0, (max_val - min_val))) * ch
        return x, y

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

            offset = int(t * 24) % 60
            for gx in range(-60, W + 60, 60):
                d.line([(gx + offset, 0), (gx + offset, H)], fill=(15, 22, 36), width=1)
            for gy in range(0, H, 60):
                d.line([(0, gy), (W, gy)], fill=(15, 22, 36), width=1)

            d.rounded_rectangle([32, 48, W - 32, 228], radius=20, fill=PANEL, outline=GRID, width=2)
            d.text((60, 74), f"REAL DATA TRADING  •  {data['years']}Y TEST", fill=CYAN, font=f_tag)
            d.text((60, 118), f"{short_label} vs 200-SMA", fill=WHITE, font=f_hero)

            cx0, cy0, cw, ch = 56, 286, W - 112, 450
            d.rounded_rectangle([32, 260, W - 32, 768], radius=20, fill=PANEL, outline=GRID, width=2)
            for k in range(5):
                gy = cy0 + int(ch * k / 4)
                d.line([(cx0, gy), (cx0 + cw, gy)], fill=GRID, width=1)

            draw_n = max(2, int(min(1.0, prog / 0.85) * len(bh)))
            bh_pts = [map_pt(i, bh[i], cx0, cy0 + 26, cw, ch - 40) for i in range(draw_n)]
            st_pts = [map_pt(i, st[i], cx0, cy0 + 26, cw, ch - 40) for i in range(draw_n)]
            d.line(bh_pts, fill=CYAN, width=6)
            d.line(st_pts, fill=GREEN, width=6)
            d.ellipse([bh_pts[-1][0] - 9, bh_pts[-1][1] - 9, bh_pts[-1][0] + 9, bh_pts[-1][1] + 9], fill=CYAN)
            d.ellipse([st_pts[-1][0] - 9, st_pts[-1][1] - 9, st_pts[-1][0] + 9, st_pts[-1][1] + 9], fill=GREEN)

            d.text((cx0 + 4, cy0 - 6), "■ Buy & Hold", fill=CYAN, font=f_sm)
            d.text((cx0 + 170, cy0 - 6), "■ 200-Day SMA", fill=GREEN, font=f_sm)

            d.rounded_rectangle([32, 800, W - 32, 972], radius=20, fill=PANEL, outline=CYAN, width=3)
            d.text((62, 824), "BUY & HOLD ($10K)", fill=CYAN, font=f_lbl)
            d.text((62, 862), f"${int(bh[draw_n - 1]):,}", fill=WHITE, font=f_big)
            d.text((W - 260, 882), f"DD: {data['bh_dd']}%", fill=RED, font=f_lbl)

            d.rounded_rectangle([32, 998, W - 32, 1170], radius=20, fill=PANEL, outline=GREEN, width=3)
            d.text((62, 1022), "200-SMA FILTER ($10K)", fill=GREEN, font=f_lbl)
            d.text((62, 1060), f"${int(st[draw_n - 1]):,}", fill=WHITE, font=f_big)
            d.text((W - 260, 1080), f"DD: {data['st_dd']}%", fill=GOLD, font=f_lbl)

            d.rectangle([32, H - 56, W - 32, H - 40], fill=GRID)
            d.rectangle([32, H - 56, 32 + int((W - 64) * prog), H - 40], fill=CYAN)
            d.text((32, H - 90), f"Educational Only  •  Yahoo Finance ({data['ticker']})", fill=MUTED, font=f_sm)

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

    print(f"[1/5] Fetching {ticker} data for Short | Voice: {voice} ({voice_tag})")
    data = fetch_backtest(ticker, years=10)

    script = build_short_script(label, data)
    audio_path = OUT_DIR / "short_voice.mp3"
    print("[2/5] Synthesizing punchy Short voiceover...")
    asyncio.run(synth_tts(script, voice, audio_path))

    safe_title = "".join(ch for ch in title if ch.isalnum() or ch in (" ", "-", "_")).strip()
    mp4_path = OUT_DIR / f"SHORT_{safe_title}.mp4"
    thumb_path = OUT_DIR / "short_thumbnail.png"

    print(f"[3/5] Rendering 9:16 Short MP4 -> {mp4_path.name}")
    render_short_video(data, short_label, audio_path, mp4_path)
    print(f"      Rendered {mp4_path.stat().st_size / (1024 * 1024):.2f} MB OK")

    print(f"[4/5] Rendering 9:16 Short thumbnail -> {thumb_path.name}")
    render_short_thumbnail(data, short_label, thumb_path)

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
    meta_path = OUT_DIR / "short_metadata.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[5/5] Saved Short metadata -> {meta_path}")


if __name__ == "__main__":
    main()
