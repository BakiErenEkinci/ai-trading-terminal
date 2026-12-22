from fastapi import FastAPI, HTTPException, Query, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from collections import defaultdict, deque
import yfinance as yf
import pandas as pd
import pandas_ta as ta
import os
import re
import time
import requests
import datetime
import asyncio
import json
from dotenv import load_dotenv

load_dotenv()
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

MEMORY_FILE = "bot_memory.json"

def load_memory():
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r") as f:
                data = json.load(f)
                return set(data.get("whales", [])), set(data.get("breakouts", []))
        except:
            return set(), set()
    return set(), set()

def save_memory(whales_set, breakouts_set):
    try:
        with open(MEMORY_FILE, "w") as f:
            json.dump({
                "whales": list(whales_set)[-1000:],
                "breakouts": list(breakouts_set)[-1000:]
            }, f)
    except:
        pass

SENT_WHALES, SENT_BREAKOUTS = load_memory()

def send_telegram_message(text: str):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML"
    }
    try:
        requests.post(url, json=payload, timeout=5)
    except Exception as e:
        print("Telegram error:", e)

async def autonomous_scanner():
    """Arka planda kimse siteye girmese bile 3 dakikada bir tarama yapan otonom motor."""
    counter = 0
    while True:
        try:
            # 1. Balina Taramasını Çalıştır (Her 3 dakikada bir)
            get_whales()
            # 2. Trend Kırılım Taramasını Çalıştır (Sadece saatte 1 kez - Kotayı korur)
            if counter % 20 == 0:
                check_breakouts_task()
        except Exception as e:
            print("Otonom tarama hatası:", e)
        
        counter += 1
        # 5 dakika bekle ve döngüyü tekrarla (Yahoo Finance kotasını korumak için)
        await asyncio.sleep(300)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Sunucu başladığında test/bilgi mesajı gönder
    send_telegram_message("🟢 <b>AI Trading Terminal Aktif!</b>\nOtonom tarayıcı başlatıldı, 7/24 piyasayı izliyor.")
    
    # Sunucu başladığında otonom tarayıcıyı da başlat
    task = asyncio.create_task(autonomous_scanner())
    yield
    # Sunucu kapanırken yapılacaklar
    task.cancel()

app = FastAPI(title="AI Trading Analysis Engine", lifespan=lifespan)

# Güvenli CORS Yapılandırması: Sadece resmi arayüz ve lokal geliştirme adreslerine izin verilir
DEFAULT_ALLOWED_ORIGINS = [
    "https://ai-trading-terminal-five.vercel.app",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
EXTRA_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=DEFAULT_ALLOWED_ORIGINS + EXTRA_ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)

# Girdi Doğrulama (Sembol formatı) ve Bellek İçi Önbellek / Rate Limit Koruması
SYMBOL_PATTERN = re.compile(r"^[A-Z0-9.\-\^=]{1,15}$")
RATE_LIMIT_WINDOW_SEC = 60
RATE_LIMIT_BUCKETS: dict[str, deque] = defaultdict(deque)
API_CACHE: dict[str, tuple[float, dict]] = {}


def get_cached_response(key: str, ttl_seconds: int):
    entry = API_CACHE.get(key)
    if entry and (time.monotonic() - entry[0]) < ttl_seconds:
        return entry[1]
    return None


def set_cached_response(key: str, payload: dict, max_entries: int = 120):
    now_mono = time.monotonic()
    if len(API_CACHE) >= max_entries:
        # Süresi dolmuş veya en eski kaydı temizle (RAM sızıntısını önler)
        oldest_key = min(API_CACHE, key=lambda k: API_CACHE[k][0])
        API_CACHE.pop(oldest_key, None)
    API_CACHE[key] = (now_mono, payload)


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") and request.method != "OPTIONS":
        forwarded_for = request.headers.get("x-forwarded-for", "")
        client_ip = (
            forwarded_for.split(",")[0].strip()
            if forwarded_for
            else (request.client.host if request.client else "unknown")
        )
        is_heavy = path in ("/api/scan", "/api/whales")
        bucket_key = f"{client_ip}:{'heavy' if is_heavy else 'standard'}"
        max_requests = 10 if is_heavy else 30

        now_mono = time.monotonic()
        if len(RATE_LIMIT_BUCKETS) > 5000:
            RATE_LIMIT_BUCKETS.clear()

        timestamps = RATE_LIMIT_BUCKETS[bucket_key]
        while timestamps and (now_mono - timestamps[0]) > RATE_LIMIT_WINDOW_SEC:
            timestamps.popleft()

        if len(timestamps) >= max_requests:
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Çok fazla istek gönderildi. Lütfen 1 dakika bekleyip tekrar deneyin."
                },
            )
        timestamps.append(now_mono)

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response

def generate_ai_analysis(current_price, rsi, macd, macd_signal, ema50, ema200, atr, bbl, bbu, stoch_k, last_volume, volume_ma):
    short_term = "Kısa vade verileri toplanıyor..."
    score = 5.0
    
    # KISA VADE ANALİZ (Stokastik, RSI, Bollinger, Hacim)
    vol_text = ""
    if pd.notna(last_volume) and pd.notna(volume_ma) and volume_ma > 0:
        if last_volume > (volume_ma * 1.5):
            vol_text = " Hacim ortalamanın çok üzerinde, hareket oldukça kuvvetli."
            score += 0.5
        elif last_volume < (volume_ma * 0.7):
            vol_text = " Hacim zayıf, bu hareket kalıcı olmayabilir."
            score -= 0.5

    if pd.notna(rsi) and pd.notna(bbl) and pd.notna(bbu):
        stoch_val = stoch_k if pd.notna(stoch_k) else 50 # Eğer stoch hesaplanamadıysa nötr kabul et
        
        is_reversal = False
        if pd.notna(last_volume) and pd.notna(volume_ma) and volume_ma > 0:
            if last_volume > (volume_ma * 1.2) and rsi < 45:
                is_reversal = True

        if current_price >= bbu:
            short_term = f"Fiyat Bollinger Üst Bandını ({bbu:.2f}) zorluyor (RSI: {rsi:.1f}). Kısa vadede kâr satışı (düzeltme) ihtimali yüksek.{vol_text}"
            score -= 1.5
        elif current_price <= bbl or is_reversal:
            if is_reversal:
                short_term = f"DİPTEN DÖNÜŞ SİNYALİ! Hisse aşırı satımda (RSI: {rsi:.1f}) ancak hacim fırlamış durumda. Bu 'Akıllı Para' (Smart Money) girişi ve güçlü bir tepki rallisi (Reversal) anlamına gelebilir."
                score += 3.5
            else:
                short_term = f"Fiyat Bollinger Alt Bandına ({bbl:.2f}) gerilemiş (Aşırı satım). Tepki alımları (sekmeler) beklenebilir.{vol_text}"
                score += 2.0
        else:
            if rsi > 55:
                short_term = f"Kısa vadeli momentum pozitif (RSI: {rsi:.1f}). Bollinger üst bandına ({bbu:.2f}) doğru hareket alanı var.{vol_text}"
                score += 1.0
            elif rsi < 45:
                short_term = f"Satış baskısı sürüyor (RSI: {rsi:.1f}). Alt banda ({bbl:.2f}) doğru geri çekilme devam edebilir.{vol_text}"
                score -= 1.0
            else:
                short_term = f"Fiyat bantlar arasında yatay seyrediyor. Net bir kırılım için hacim beklenmeli.{vol_text}"
    elif pd.notna(rsi):
         # Sadece RSI varsa
         if rsi > 70:
             short_term = f"Aşırı alım bölgesinde (RSI: {rsi:.1f}). Kâr satışları gelebilir.{vol_text}"
             score -= 1.0
         elif rsi < 40 and pd.notna(last_volume) and pd.notna(volume_ma) and last_volume > (volume_ma * 1.2):
             short_term = f"DİPTEN DÖNÜŞ SİNYALİ! Hisse ucuzlamış (RSI: {rsi:.1f}) ve hacim artmış. Tepki alımları güçlü olabilir."
             score += 3.0
         elif rsi < 30:
             short_term = f"Aşırı satım bölgesinde (RSI: {rsi:.1f}). Tepki alımları görülebilir.{vol_text}"
             score += 1.5
         else:
             short_term = f"Kısa vadede nötr bir seyir var (RSI: {rsi:.1f}).{vol_text}"

    # ORTA VADE ANALİZ (MACD, EMA 50)
    mid_term = "Veri yetersiz olduğu için orta vade analizi yapılamadı."
    if pd.notna(ema50) and pd.notna(macd):
        if current_price > ema50:
            if macd > macd_signal:
                mid_term = f"Fiyat 50 birimlik ortalamanın ({ema50:.2f}) üzerinde ve MACD pozitif. Orta vadeli trend güçlü."
                score += 2.0
            else:
                mid_term = f"Fiyat 50 ortalamanın üzerinde ancak MACD zayıflıyor. Dinlenmeye (konsolidasyona) geçebilir."
                score += 0.5
        else:
            mid_term = f"Fiyat 50 birimlik ortalamanın ({ema50:.2f}) altında. Orta vadede baskı sürüyor, yükseliş için ortalama aşılmalı."
            score -= 1.5

    # UZUN VADE ANALİZ (EMA 50 vs EMA 200 - Trend)
    long_term = "Uzun vadeli analiz için yeterli veri (200 mum) oluşmadı. Lütfen 1Y veya 5Y zaman dilimini seçin."
    if pd.notna(ema50) and pd.notna(ema200):
        if ema50 > ema200:
            long_term = f"50 EMA, 200 EMA'nın üzerinde (Golden Cross trendi sürüyor). Uzun vadeli yön yukarı."
            score += 2.0
        else:
            is_reversal = (pd.notna(rsi) and rsi < 45 and pd.notna(last_volume) and pd.notna(volume_ma) and last_volume > (volume_ma * 1.2))
            if is_reversal:
                long_term = f"50 EMA, 200 EMA'nın altında (Death Cross). Uzun vadeli trend düşüşte olsa da, kısa vadedeki hacimli dip alımları bir trend dönüşünün (Reversal) ilk ayak izleri olabilir."
                score -= 0.5 # Ağır ceza kesmiyoruz çünkü dip alımı tespit ettik
            else:
                long_term = f"50 EMA, 200 EMA'nın altında (Death Cross etkisi). Ayı piyasası (düşüş) koşulları hakim."
                score -= 2.0

    score = max(0.0, min(10.0, score))

    summary = ""
    if score >= 7.5:
        summary = "Kantitatif (Quant) verilere göre güçlü ALIM bölgesi. Risk/Ödül oranı yüksek."
    elif score >= 5.0:
        summary = "Nötr piyasa koşulları. Konsolidasyon (yatay gidiş) mevcut."
    else:
        summary = "Zayıf teknik yapı. Düşüş riski yüksek, SATIŞ baskısı devam ediyor."

    # Fiyat Hedefleri (Price Projections) - ATR (Volatilite) bazlı
    # Eğer ATR hesaplanamamışsa standart % üzerinden hesapla
    short_low, short_high = 0, 0
    mid_low, mid_high = 0, 0
    long_low, long_high = 0, 0

    if pd.notna(atr) and atr > 0:
        short_low = max(0.0, current_price - (atr * 2.5))
        short_high = current_price + (atr * 2.5)
        
        mid_low = max(0.0, current_price - (atr * 6.0))
        mid_high = current_price + (atr * 6.0)
        
        long_low = max(0.0, current_price - (atr * 15.0))
        long_high = current_price + (atr * 15.0)
    else:
        short_low = current_price * 0.95
        short_high = current_price * 1.05
        mid_low = current_price * 0.85
        mid_high = current_price * 1.15
        long_low = current_price * 0.70
        long_high = current_price * 1.30

    return {
        "score": round(score, 1),
        "summary": summary,
        "details": {
            "short_term": short_term,
            "mid_term": mid_term,
            "long_term": long_term,
        },
        "price_targets": {
            "short_term": {"low": round(short_low, 2), "high": round(short_high, 2)},
            "mid_term": {"low": round(mid_low, 2), "high": round(mid_high, 2)},
            "long_term": {"low": round(long_low, 2), "high": round(long_high, 2)}
        }
    }

@app.get("/api/analyze")
def analyze_symbol(symbol: str = "THYAO.IS", timeframe: str = "1Y"):
    try:
        symbol = symbol.strip().upper()
        timeframe = timeframe.strip().upper()

        if not SYMBOL_PATTERN.match(symbol):
            raise HTTPException(
                status_code=400,
                detail="Geçersiz sembol formatı. Örn: THYAO.IS, AAPL, BTC-USD",
            )

        tf_map = {
            "1G": {"period": "1d", "interval": "5m"},
            "1H": {"period": "5d", "interval": "15m"},
            "1A": {"period": "1mo", "interval": "1h"},
            "1Y": {"period": "1y", "interval": "1d"},
            "5Y": {"period": "5y", "interval": "1wk"}
        }
        if timeframe not in tf_map:
            raise HTTPException(status_code=400, detail="Geçersiz zaman dilimi seçildi.")
        tf = tf_map[timeframe]

        cache_key = f"analyze:{symbol}:{timeframe}"
        cached = get_cached_response(cache_key, ttl_seconds=60)
        if cached is not None:
            return cached

        ticker = yf.Ticker(symbol)
        df = ticker.history(period=tf["period"], interval=tf["interval"])

        if df.empty and "." not in symbol and "-" not in symbol:
            symbol = symbol + ".IS"
            ticker = yf.Ticker(symbol)
            df = ticker.history(period=tf["period"], interval=tf["interval"])

        if df.empty:
            raise ValueError(f"{symbol} sembolü için veri bulunamadı.")

        df = df.dropna()

        if len(df) < 10:
            raise ValueError("Analiz için yeterli veri yok.")

        # İndikatörleri Hesapla
        if len(df) > 14:
            df.ta.rsi(length=14, append=True)
            df.ta.atr(length=14, append=True)
            try:
                df.ta.stoch(append=True) # STOCHk_14_3_3
            except:
                pass
            df.ta.macd(fast=12, slow=26, signal=9, append=True)
            
        if len(df) > 20:
            df.ta.bbands(length=20, std=2, append=True) # BBL_20_2.0, BBM_20_2.0, BBU_20_2.0
            
        if len(df) > 50:
            df.ta.ema(length=50, append=True)
        if len(df) > 200:
            df.ta.ema(length=200, append=True)

        last_row = df.iloc[-1]
        
        current_price = last_row['Close']
        rsi = last_row['RSI_14'] if 'RSI_14' in df.columns else pd.NA
        macd = last_row['MACD_12_26_9'] if 'MACD_12_26_9' in df.columns else pd.NA
        macd_signal = last_row['MACDs_12_26_9'] if 'MACDs_12_26_9' in df.columns else pd.NA
        ema50 = last_row['EMA_50'] if 'EMA_50' in df.columns else pd.NA
        ema200 = last_row['EMA_200'] if 'EMA_200' in df.columns else pd.NA
        
        atr = last_row['ATRr_14'] if 'ATRr_14' in df.columns else pd.NA
        bbl = last_row['BBL_20_2.0'] if 'BBL_20_2.0' in df.columns else pd.NA
        bbu = last_row['BBU_20_2.0'] if 'BBU_20_2.0' in df.columns else pd.NA
        
        # Stoch sütun ismi versiyonlara göre değişebiliyor, yakalamaya çalışalım
        stoch_col = [col for col in df.columns if col.startswith('STOCHk')]
        stoch_k = last_row[stoch_col[0]] if stoch_col and len(stoch_col) > 0 else pd.NA
        
        # Hacim ortalamasını hesapla
        volume_ma = df['Volume'].rolling(window=20).mean().iloc[-1] if 'Volume' in df.columns and len(df) >= 20 else pd.NA
        last_volume = last_row['Volume'] if 'Volume' in df.columns else pd.NA

        analysis = generate_ai_analysis(
            current_price, rsi, macd, macd_signal, ema50, ema200, 
            atr, bbl, bbu, stoch_k, last_volume, volume_ma
        )

        chart_data = []
        recent_df = df.tail(500)
        for date, row in recent_df.iterrows():
            chart_data.append({
                "time": int(date.timestamp()),
                "open": row['Open'],
                "high": row['High'],
                "low": row['Low'],
                "close": row['Close'],
                "volume": int(row.get('Volume', 0))
            })

        def safe_round(val):
            return round(val, 2) if pd.notna(val) else None

        # Haberleri (News) Çek
        news = []
        try:
            raw_news = ticker.news
            if raw_news:
                for n in raw_news[:5]:
                    content = n.get("content", {})
                    title = content.get("title", "")
                    publisher = content.get("provider", {}).get("displayName", "Yahoo Finance")
                    link = content.get("clickThroughUrl", {}).get("url", "")
                    
                    # Eğer yeni formattaysa al, eski formattaysa n'den almayı dene
                    if not title:
                        title = n.get("title", "")
                        publisher = n.get("publisher", "Yahoo Finance")
                        link = n.get("link", "")
                        
                    if title:
                        safe_link = (
                            link
                            if isinstance(link, str)
                            and link.startswith(("https://", "http://"))
                            else ""
                        )
                        news.append({
                            "title": title,
                            "publisher": publisher,
                            "link": safe_link
                        })
        except:
            pass

        result = {
            "symbol": symbol.upper(),
            "current_price": safe_round(current_price),
            "indicators": {
                "rsi": safe_round(rsi),
                "macd": safe_round(macd),
                "ema50": safe_round(ema50),
                "ema200": safe_round(ema200),
                "atr": safe_round(atr),
                "bb_lower": safe_round(bbl),
                "bb_upper": safe_round(bbu)
            },
            "analysis": analysis,
            "chart_data": chart_data,
            "news": news
        }
        set_cached_response(cache_key, result)
        return result

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        print(f"[ERROR] analyze_symbol ({symbol}):", e)
        if "too many requests" in str(e).lower() or "rate limit" in str(e).lower():
            raise HTTPException(
                status_code=429,
                detail="Veri sağlayıcı (Yahoo Finance) yoğunluğu. Lütfen 1-2 dakika sonra tekrar deneyin.",
            )
        raise HTTPException(
            status_code=500,
            detail="Veri analiz edilirken sunucu tarafında geçici bir hata oluştu.",
        )

# Katılım Endeksi (Halal) etiketli semboller (Örnek Liste)
KATILIM_HISSELERI = {
    "ASELS.IS", "BIMAS.IS", "THYAO.IS", "PGSUS.IS", "TUPRS.IS", 
    "FROTO.IS", "ENKAI.IS", "ALARK.IS", "KCHOL.IS", "MIATK.IS"
}

# Taranacak sembol havuzu (BIST ve Major Kriptolar)
SCAN_POOL = [
    "AKBNK.IS", "ALARK.IS", "ASELS.IS", "ASTOR.IS", "BIMAS.IS", 
    "BRSAN.IS", "CWENE.IS", "EKGYO.IS", "ENKAI.IS", "EREGL.IS", 
    "FROTO.IS", "GARAN.IS", "GUBRF.IS", "HEKTS.IS", "ISCTR.IS", 
    "KCHOL.IS", "KONTIL.IS", "KOZAA.IS", "KOZAL.IS", "KRDMD.IS", 
    "ODAS.IS", "OYAKC.IS", "PETKM.IS", "PGSUS.IS", "SAHOL.IS", 
    "SASA.IS", "SISE.IS", "TCELL.IS", "THYAO.IS", "TOASO.IS", 
    "TUPRS.IS", "YKBNK.IS", "MIATK.IS", "BTC-USD", "ETH-USD", 
    "SOL-USD", "BNB-USD", "XRP-USD", "ADA-USD"
]

@app.get("/api/scan")
def scan_opportunities():
    try:
        cached = get_cached_response("scan:all", ttl_seconds=300)
        if cached is not None:
            return cached

        # 6 Aylık veri çekiyoruz (EMA 50 ve geniş trend için yeterli)
        # Yahoo Finance 'Too Many Requests' hatasını önlemek için threads=False yapıldı
        data = yf.download(SCAN_POOL, period="6mo", interval="1d", group_by="ticker", threads=False)
        
        opportunities = []
        
        for symbol in SCAN_POOL:
            try:
                df = data[symbol].copy()
                df = df.dropna()
                
                if len(df) < 50:
                    continue
                
                # İndikatörleri Pandas TA ile hızlıca hesapla
                df.ta.rsi(length=14, append=True)
                df.ta.macd(fast=12, slow=26, signal=9, append=True)
                df.ta.ema(length=50, append=True)
                if len(df) > 200:
                    df.ta.ema(length=200, append=True)
                df.ta.bbands(length=20, std=2, append=True)
                
                last_row = df.iloc[-1]
                prev_row = df.iloc[-2]
                
                price = last_row['Close']
                rsi = last_row['RSI_14'] if 'RSI_14' in df.columns else pd.NA
                macd = last_row['MACD_12_26_9'] if 'MACD_12_26_9' in df.columns else pd.NA
                macd_sig = last_row['MACDs_12_26_9'] if 'MACDs_12_26_9' in df.columns else pd.NA
                ema50 = last_row['EMA_50'] if 'EMA_50' in df.columns else pd.NA
                bbl = last_row['BBL_20_2.0'] if 'BBL_20_2.0' in df.columns else pd.NA
                
                prev_macd = prev_row['MACD_12_26_9'] if 'MACD_12_26_9' in df.columns else pd.NA
                prev_macd_sig = prev_row['MACDs_12_26_9'] if 'MACDs_12_26_9' in df.columns else pd.NA
                
                vol_ma = df['Volume'].rolling(window=20).mean().iloc[-1] if 'Volume' in df.columns else pd.NA
                last_vol = last_row['Volume'] if 'Volume' in df.columns else pd.NA
                
                if pd.isna(rsi) or pd.isna(vol_ma) or vol_ma == 0:
                    continue
                    
                vol_ratio = last_vol / vol_ma
                
                score = 0.0
                reasons = []
                
                # 1. MACD AL SİNYALİ (Kesişim)
                if pd.notna(macd) and pd.notna(macd_sig) and pd.notna(prev_macd) and pd.notna(prev_macd_sig):
                    if prev_macd <= prev_macd_sig and macd > macd_sig:
                        score += 3.0
                        reasons.append("MACD Alım Sinyali")
                    elif macd > macd_sig:
                        score += 1.0 # Trend devam
                        
                # 2. RSI UCUZLUK / REVERSAL (Kullanıcının asıl istediği olay)
                if rsi < 45 and vol_ratio > 1.2:
                    score += 4.0
                    reasons.append("Hacimli Dip Dönüşü (Reversal)")
                elif rsi < 35:
                    score += 2.0
                    reasons.append("Aşırı Satım (Ucuzluk)")
                    
                # 3. EMA TREND KIRILIMI
                if pd.notna(ema50):
                    prev_price = prev_row['Close']
                    if prev_price < ema50 and price > ema50:
                        score += 3.0
                        reasons.append("50 Günlük EMA Kırılımı")
                    elif price > ema50:
                        score += 1.0 # Güçlü trend
                        
                # 4. BOLLINGER SEKMESİ
                if pd.notna(bbl):
                    prev_bbl = prev_row['BBL_20_2.0'] if 'BBL_20_2.0' in df.columns else 0
                    if price <= bbl or (prev_price <= prev_bbl and price > bbl):
                        score += 2.0
                        reasons.append("Bollinger Alt Bandı Tepkisi")
                        
                # 5. HACİM ONAYI
                if vol_ratio > 1.5:
                    score += 1.5
                    if "Hacimli Dip Dönüşü (Reversal)" not in reasons:
                        reasons.append("Anormal Hacim (Smart Money)")

                # Toplam skoru sınırla (Maksimum 10)
                score = min(10.0, score)

                # Sadece skoru 5.0 ve üzeri olanları potansiyel fırsat olarak gör
                if score >= 5.0:
                    reason_str = " | ".join(reasons[:2]) if reasons else "Genel Teknik Görünüm Pozitif"
                    if len(reasons) > 2:
                         reason_str += " ve dahası..."
                         
                    opportunities.append({
                        "symbol": symbol,
                        "price": round(float(price), 2),
                        "score": round(float(score), 1),
                        "reason": reason_str,
                        "volume_ratio": round(float(vol_ratio), 1),
                        "rsi": round(float(rsi), 1),
                        "is_katilim": symbol in KATILIM_HISSELERI
                    })
                    
            except Exception as e:
                continue
                
        # Fırsatları Fırsat Skoruna göre büyükten küçüğe sırala ve sadece en iyi 12 hisseyi döndür
        opportunities.sort(key=lambda x: x["score"], reverse=True)
        top_opportunities = opportunities[:12]

        result = {"opportunities": top_opportunities}
        set_cached_response("scan:all", result)
        return result

    except Exception as e:
        print("[ERROR] scan_opportunities:", e)
        if "too many requests" in str(e).lower() or "rate limit" in str(e).lower():
            raise HTTPException(
                status_code=429,
                detail="Veri sağlayıcı (Yahoo Finance) yoğunluğu. Lütfen birkaç dakika sonra tekrar deneyin.",
            )
        raise HTTPException(
            status_code=500,
            detail="Piyasa taraması sırasında geçici bir sunucu hatası oluştu.",
        )

@app.get("/api/whales")
def get_whales():
    """
    Son 15 dakikalık verilerde hacmi %300'den fazla artan hisseleri bulur (Balina Atağı).
    """
    try:
        cached = get_cached_response("whales:all", ttl_seconds=90)
        if cached is not None:
            return cached

        # Son 1 günün 15 dakikalık mumları. Hızlı tarama için threads=False
        data = yf.download(SCAN_POOL, period="1d", interval="15m", group_by="ticker", threads=False)
        whales = []
        
        for symbol in SCAN_POOL:
            try:
                df = data[symbol].copy()
                df = df.dropna()
                
                if len(df) < 20:
                    continue
                    
                # 20 periyotluk (5 saatlik) hacim ortalaması
                vol_ma = df['Volume'].rolling(window=20).mean()
                
                last_row = df.iloc[-1]
                last_vol = last_row['Volume']
                last_vol_ma = vol_ma.iloc[-1]
                
                if pd.isna(last_vol) or pd.isna(last_vol_ma) or last_vol_ma == 0:
                    continue
                    
                ratio = last_vol / last_vol_ma
                
                # Mum eskiyse (Piyasa kapalıyken son kalan mumu defalarca göstermemesi için)
                last_time = df.index[-1]
                if last_time.tzinfo is not None:
                    last_utc = last_time.tz_convert('UTC').tz_localize(None)
                else:
                    last_utc = last_time
                now = pd.Timestamp.utcnow().tz_localize(None)
                
                if (now - last_utc).total_seconds() > 3600:
                    continue
                
                if ratio > 3.0:
                    # Mum yeşil mi kırmızı mı? (Alım mı Satım mı?)
                    direction = "pump" if last_row['Close'] >= last_row['Open'] else "dump"
                    time_str = str(df.index[-1].strftime("%H:%M"))
                    
                    whale_id = f"{symbol}_{time_str}"
                    is_new = whale_id not in SENT_WHALES
                    
                    whales.append({
                        "symbol": symbol,
                        "ratio": round(float(ratio), 1),
                        "direction": direction,
                        "price": round(float(last_row['Close']), 2),
                        "time": time_str,
                        "is_new": is_new
                    })
                    
                    # Telegram bildirim mekanizması (aynı mum için tekrar atılmasın diye kontrol)
                    if is_new:
                        direction_text = "🐳 ALIM (Pump)" if direction == "pump" else "🩸 SATIŞ (Dump)"
                        msg = f"🚨 <b>BALİNA ALARMI</b> 🚨\n\n"
                        msg += f"<b>Hisse:</b> {symbol}\n"
                        msg += f"<b>Yön:</b> {direction_text}\n"
                        msg += f"<b>Son Fiyat:</b> {round(float(last_row['Close']), 2)}\n"
                        msg += f"<b>Hacim Patlaması:</b> %{round(float(ratio)*100)}\n"
                        msg += f"<b>Zaman:</b> {time_str}"
                        
                        send_telegram_message(msg)
                        SENT_WHALES.add(whale_id)
                        save_memory(SENT_WHALES, SENT_BREAKOUTS)
            except Exception as e:
                continue
                
        # Orana göre sırala, en büyük balinalar en üstte
        whales.sort(key=lambda x: x["ratio"], reverse=True)
        result = {"whales": whales[:5]} # Çok fazla bildirim gitmemesi için en büyük 5 taneyi döndür
        set_cached_response("whales:all", result)
        return result
        
    except Exception as e:
        print("[ERROR] get_whales:", e)
        raise HTTPException(
            status_code=500,
            detail="Balina taraması sırasında geçici bir sunucu hatası oluştu.",
        )

def check_breakouts_task():
    try:
        # EMA 50'nin matematiksel olarak tam oturması (milimetrik hesap) için 6 aylık veri çekiyoruz
        data = yf.download(SCAN_POOL, period="6mo", interval="1d", group_by="ticker", threads=False)
        for symbol in SCAN_POOL:
            try:
                df = data[symbol].copy()
                df = df.dropna()
                if len(df) < 50:
                    continue
                
                df.ta.ema(length=50, append=True)
                df.ta.bbands(length=20, std=2, append=True)
                
                last_row = df.iloc[-1]
                prev_row = df.iloc[-2]
                
                current_price = float(last_row['Close'])
                prev_price = float(prev_row['Close'])
                ema50 = float(last_row['EMA_50']) if 'EMA_50' in df.columns else None
                bbu = float(last_row['BBU_20_2.0']) if 'BBU_20_2.0' in df.columns else None
                
                if not ema50 or not bbu:
                    continue
                
                # Kırılım mantığı: Dün direncin altında kapatıp, bugün üstüne mi çıktı?
                is_ema_breakout = prev_price <= ema50 and current_price > ema50
                is_bbu_breakout = prev_price <= bbu and current_price > bbu
                
                if is_ema_breakout or is_bbu_breakout:
                    today_str = datetime.datetime.now().strftime("%Y-%m-%d")
                    breakout_id = f"{symbol}_{today_str}"
                    
                    if breakout_id not in SENT_BREAKOUTS:
                        reason = "50 Günlük Ortalama (EMA50) Kırılımı" if is_ema_breakout else "Bollinger Üst Bant Patlaması"
                        
                        msg = f"🚀 <b>TREND KIRILIMI (Breakout)</b> 🚀\n\n"
                        msg += f"<b>Hisse:</b> {symbol}\n"
                        msg += f"<b>Kırılan Direnç:</b> {reason}\n"
                        msg += f"<b>Canlı Fiyat:</b> {round(current_price, 2)}\n"
                        msg += f"<b>Direnç Seviyesi:</b> {round(ema50 if is_ema_breakout else bbu, 2)}\n"
                        msg += f"<b>Zaman:</b> Günlük (1D) Onay\n\n"
                        msg += "<i>Smart Money alım bölgesine girildi.</i>"
                        
                        send_telegram_message(msg)
                        SENT_BREAKOUTS.add(breakout_id)
                        save_memory(SENT_WHALES, SENT_BREAKOUTS)
            except Exception as e:
                continue
    except Exception as e:
        print("Breakout scan error:", e)

@app.get("/")
def health_check():
    return {"status": "ok", "message": "AI Trading Terminal is running 24/7. Autonomous scanner is active."}

if __name__ == "__main__":
    import uvicorn
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host=host, port=port)
