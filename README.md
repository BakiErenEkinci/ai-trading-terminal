# AI Trading Terminal 🐳

AI Trading Terminal, piyasadaki (BIST 100 ve Kripto) hisse ve varlıkları 7/24 tarayan, "Akıllı Para" (Smart Money) hareketlerini ve Balina Ataklarını (Whale Attacks) gerçek zamanlı tespit edip Telegram üzerinden bildirim gönderen gelişmiş bir algoritmik analiz platformudur.

## 🚀 Özellikler

- **Canlı Balina Radarı:** Piyasayı her 3 dakikada bir tarar. 15 dakikalık periyotta hacmi 3 katına (%300) çıkan hisseleri yakalar ve Telegram'dan anında "Alım/Satım" yönlü bildirim atar.
- **Kantitatif Analiz (Quant):** EMA 50/200, MACD, RSI, Bollinger Bantları ve Stokastik osilatörleri kullanarak hisselere "Fırsat Skoru (0-10)" atar.
- **Bilingual Modern Arayüz:** Hem Türkçe hem İngilizce destekli, karanlık tema (dark mode) odaklı, Next.js tabanlı profesyonel terminal arayüzü.
- **Canlı Haber Akışı:** Yahoo Finance üzerinden hisselere ait en son gelişmeleri arayüze anlık düşürür.

## 🛠 Mimari

- **Backend:** Python, FastAPI, Pandas-TA, YFinance
- **Frontend:** Next.js (React), TailwindCSS, Lucide Icons
- **Bildirim:** Telegram Bot API
- **Veri Kaynağı:** Yahoo Finance (%100 Ücretsiz & Limitsiz)

## ☁️ Buluta Dağıtım (Render.com)

Bu projenin arka plan (backend) kısmı Render.com gibi bulut sistemlerine yüklenebilir. 
Render üzerinde yeni bir **"Web Service"** oluştururken:
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `uvicorn main:app --host 0.0.0.0 --port 10000`
- **Environment Variables:** `TELEGRAM_BOT_TOKEN` ve `TELEGRAM_CHAT_ID` değişkenlerini eklemeyi unutmayın!

*(Not: Uygulamanın 7/24 uyumadan bildirim atabilmesi için UptimeRobot ile Render adresinize 5 dakikada bir ping atmanız tavsiye edilir.)*

## 👨‍💻 Geliştirici
Bu proje Eren tarafından, yapay zeka destekli algoritmik trade vizyonuyla geliştirilmiştir.
