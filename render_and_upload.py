#!/usr/bin/env python3
"""Real Data Trading - Zero-Touch Cloud Video Pipeline (GitHub Actions)"""
import asyncio, datetime as dt, json, math, os, subprocess
from pathlib import Path
import numpy as np, pandas as pd, yfinance as yf
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path("out")
OUT_DIR.mkdir(parents=True, exist_ok=True)
FOLDER_ID = os.environ.get("GDRIVE_FOLDER_ID", "1L6RZvwIE7MjMleAzjVfvvVaZEI2Ak3L8").strip()
TOPIC_OVERRIDE = os.environ.get("TOPIC_OVERRIDE", "").strip()

TICKER_ROTATION = [
    ("GLD", "Gold (GLD)", "Does the 200-Day Moving Average Beat Gold Buy & Hold?"),
    ("SPY", "S&P 500 (SPY)", "200-Day Moving Average vs Buy & Hold on S&P 500"),
    ("QQQ", "Nasdaq-100 (QQQ)", "What Actually Happens When You Time QQQ with the 200-SMA?"),
    ("TQQQ", "3x Nasdaq (TQQQ)", "TQQQ vs QQQ: What a 200-Day Filter Changes"),
    ("EURUSD=X", "EUR/USD", "Does Trend Following Still Work on EUR/USD?"),
]
VOICES = [("en-US-AndrewNeural", "RoundA_Male"), ("en-US-AvaNeural", "RoundB_Female")]
W, H, FPS = 1280, 720, 18
BG, PANEL, GRID = (7, 11, 20), (13, 20, 34), (26, 37, 58)
CYAN, GREEN, RED, GOLD = (0, 229, 255), (0, 230, 118), (255, 82, 82), (255, 196, 61)
WHITE, MUTED = (240, 245, 252), (140, 155, 180)

def load_font(size, bold=False):
    paths = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for p in paths:
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def fetch_backtest(ticker, years=10):
    end = dt.date.today()
    start = end - dt.timedelta(days=365 * years)
    df = yf.download(ticker, start=str(start), end=str(end), progress=False, auto_adjust=True)
    if df.empty or len(df) < 300: raise RuntimeError(f"Insufficient data for {ticker}")
    close = df["Close"].iloc[:, 0] if isinstance(df["Close"], pd.DataFrame) else df["Close"]
    close = close.dropna()
    rets = close.pct_change().fillna(0.0)
    sma200 = close.rolling(200).mean()
    sig = (close > sma200).shift(1).fillna(0.0)
    bh_eq, st_eq = (1.0 + rets).cumprod(), (1.0 + rets * sig).cumprod()
    n_years = max(1.0, len(close) / 252.0)
    def stats(eq):
        final = float(eq.iloc[-1])
        cagr = (final ** (1.0 / n_years) - 1.0) * 100.0
        dd = ((eq / eq.cummax()) - 1.0).min() * 100.0
        return final, cagr, float(dd)
    bh_f, bh_c, bh_d = stats(bh_eq)
    st_f, st_c, st_d = stats(st_eq)
    idx = np.linspace(0, len(close) - 1, 160).astype(int)
    return {
        "ticker": ticker, "years": round(n_years, 1),
        "bh_final": round(bh_f * 10000), "bh_cagr": round(bh_c, 1), "bh_dd": round(bh_d, 1),
        "st_final": round(st_f * 10000), "st_cagr": round(st_c, 1), "st_dd": round(st_d, 1),
        "switches": int((sig.diff().abs() > 0).sum()), "time_in": round(float(sig.mean() * 100.0), 1),
        "bh_curve": [float(bh_eq.iloc[i]) * 10000 for i in idx],
        "st_curve": [float(st_eq.iloc[i]) * 10000 for i in idx],
    }

def build_script(label, d):
    win = "Buy and Hold" if d["bh_final"] >= d["st_final"] else "the 200-Day Moving Average filter"
    return (
        f"Here is what ten thousand dollars turned into on {label} over the past {d['years']} years, "
        f"comparing Buy and Hold against the 200-day moving average rule. Educational backtest only, not financial advice. "
        f"Buy and Hold turned ten thousand dollars into {d['bh_final']:,} dollars, at {d['bh_cagr']} percent per year, "
        f"with a maximum drawdown of {d['bh_dd']} percent. The 200-day moving average rule turned ten thousand dollars into "
        f"{d['st_final']:,} dollars, at {d['st_cagr']} percent per year, with a worst drawdown of {d['st_dd']} percent, "
        f"staying invested {d['time_in']} percent of days across {d['switches']} switches. "
        f"Overall, {win} finished higher in dollars, while the moving average trades upside for drawdown control. "
        f"Subscribe to Real Data Trading for more real historical backtests."
    )

async def synth_tts(text, voice, out_mp3):
    import edge_tts
    await edge_tts.Communicate(text=text, voice=voice, rate="+4%").save(str(out_mp3))

def get_duration(p):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(p)], text=True).strip())

def render_video(data, title, label, audio_path, out_mp4):
    dur = get_duration(audio_path)
    frames = max(1, int(math.ceil(dur * FPS)))
    f_tag, f_sub, f_big, f_sm, f_t = load_font(22, True), load_font(24), load_font(54, True), load_font(20), load_font(28, True)
    bh, st = data["bh_curve"], data["st_curve"]
    mx, mn = max(max(bh), max(st)) * 1.12, min(min(bh), min(st)) * 0.90
    def mp(i, v): return 56 + (i / (len(bh) - 1)) * 820, 612 - ((v - mn) / max(1.0, mx - mn)) * 440
    cmd = ["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(audio_path),"-c:v","libx264","-preset","veryfast","-crf","23","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-ar","48000","-shortest","-movflags","+faststart",str(out_mp4)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for fi in range(frames):
            t = fi / FPS; prog = t / max(0.1, dur)
            img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
            off = int(t * 22) % 64
            for gx in range(-64, W + 64, 64): d.line([(gx + off, 0), (gx + off, H)], fill=(15, 22, 36), width=1)
            for gy in range(0, H, 64): d.line([(0, gy), (W, gy)], fill=(15, 22, 36), width=1)
            d.rounded_rectangle([40, 28, W - 40, 118], radius=16, fill=PANEL, outline=GRID, width=2)
            d.text((68, 42), f"REAL DATA TRADING  •  {label.upper()}  •  {data['years']}Y BACKTEST", fill=CYAN, font=f_tag)
            d.text((68, 72), title[:62], fill=WHITE, font=f_t)
            d.rounded_rectangle([40, 138, 900, 650], radius=18, fill=PANEL, outline=GRID, width=2)
            for k in range(5): d.line([(56, 152 + int(470 * k / 4)), (876, 152 + int(470 * k / 4))], fill=GRID, width=1)
            n = max(2, int(min(1.0, prog / 0.85) * len(bh)))
            bp, sp = [mp(i, bh[i]) for i in range(n)], [mp(i, st[i]) for i in range(n)]
            d.line(bp, fill=CYAN, width=4); d.line(sp, fill=GREEN, width=4)
            d.ellipse([bp[-1][0]-7, bp[-1][1]-7, bp[-1][0]+7, bp[-1][1]+7], fill=CYAN)
            d.ellipse([sp[-1][0]-7, sp[-1][1]-7, sp[-1][0]+7, sp[-1][1]+7], fill=GREEN)
            d.text((68, 150), "Buy & Hold", fill=CYAN, font=f_sm); d.text((200, 150), "200-Day SMA Filter", fill=GREEN, font=f_sm)
            d.rounded_rectangle([922, 138, W - 40, 386], radius=18, fill=PANEL, outline=CYAN, width=2)
            d.text((948, 160), "BUY & HOLD ($10K)", fill=CYAN, font=f_tag)
            d.text((948, 200), f"${int(bh[n-1]):,}", fill=WHITE, font=f_big)
            d.text((948, 282), f"CAGR: {data['bh_cagr']}%", fill=GREEN if data['bh_cagr']>=0 else RED, font=f_sub)
            d.text((948, 322), f"Max DD: {data['bh_dd']}%", fill=RED, font=f_sub)
            d.rounded_rectangle([922, 404, W - 40, 650], radius=18, fill=PANEL, outline=GREEN, width=2)
            d.text((948, 426), "200-SMA FILTER ($10K)", fill=GREEN, font=f_tag)
            d.text((948, 466), f"${int(st[n-1]):,}", fill=WHITE, font=f_big)
            d.text((948, 548), f"CAGR: {data['st_cagr']}%", fill=GREEN if data['st_cagr']>=0 else RED, font=f_sub)
            d.text((948, 588), f"Max DD: {data['st_dd']}%  •  {data['switches']} sw", fill=GOLD, font=f_sm)
            d.rectangle([40, H - 36, W - 40, H - 24], fill=GRID)
            d.rectangle([40, H - 36, 40 + int((W - 80) * prog), H - 24], fill=CYAN)
            d.text((40, H - 62), f"Educational Backtest Only  •  Source: Yahoo Finance ({data['ticker']})", fill=MUTED, font=f_sm)
            proc.stdin.write(img.tobytes())
    finally:
        proc.stdin.close()
        if proc.wait() != 0: raise RuntimeError("FFmpeg failed")

def upload_to_drive(mp4_path, display_name):
    sa_raw = os.environ.get("GDRIVE_SERVICE_ACCOUNT_JSON", "").strip()
    if not sa_raw:
        print("WARN: GDRIVE_SERVICE_ACCOUNT_JSON secret missing; skipping upload.")
        return ""
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    creds = service_account.Credentials.from_service_account_info(json.loads(sa_raw), scopes=["https://www.googleapis.com/auth/drive"])
    svc = build("drive", "v3", credentials=creds)
    c = svc.files().create(body={"name": display_name, "parents": [FOLDER_ID]}, media_body=MediaFileUpload(str(mp4_path), mimetype="video/mp4", resumable=True), fields="id,name,webViewLink").execute()
    print("UPLOADED:", c)
    return c.get("webViewLink", "")

def main():
    day_num = dt.date.today().toordinal()
    ticker, label, default_title = TICKER_ROTATION[day_num % len(TICKER_ROTATION)]
    title = TOPIC_OVERRIDE if TOPIC_OVERRIDE else default_title
    voice, vtag = VOICES[day_num % len(VOICES)]
    print(f"Rendering {ticker} ({label}) | Voice: {voice} ({vtag})")
    data = fetch_backtest(ticker, 10)
    audio_path = OUT_DIR / "voice.mp3"
    asyncio.run(synth_tts(build_script(label, data), voice, audio_path))
    safe = "".join(c for c in title if c.isalnum() or c in (" ", "-", "_")).strip()
    mp4_path = OUT_DIR / f"{safe}.mp4"
    render_video(data, title, label, audio_path, mp4_path)
    print(f"Rendered {mp4_path.stat().st_size/(1024*1024):.2f} MB")
    upload_to_drive(mp4_path, f"{safe}.mp4")

if __name__ == "__main__":
    main()
