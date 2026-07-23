<div align="center">
  
# 🤖 AI Trading Terminal & Whale Radar 🐳

<p align="center">
  <b>BIST 100 ve Kripto paralar için 7/24 kesintisiz "Akıllı Para" takip, analiz ve sinyal platformu.</b>
</p>

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688.svg?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Next.js](https://img.shields.io/badge/Next.js-14-black.svg?style=for-the-badge&logo=next.js&logoColor=white)](https://nextjs.org/)
[![Render](https://img.shields.io/badge/Deployed_on-Render-46E3B7.svg?style=for-the-badge&logo=render&logoColor=white)](https://render.com)
[![Telegram](https://img.shields.io/badge/Telegram-Bot_API-2CA5E0.svg?style=for-the-badge&logo=telegram&logoColor=white)](https://core.telegram.org/bots)

</div>

<br>
<div align="center">
  <img src="assets/terminal.png" alt="AI Trading Terminal Arayüzü" width="800" style="border-radius: 10px; box-shadow: 0 4px 15px rgba(0,0,0,0.5);"/>
  <br><br>
  <img src="assets/telegram.png" alt="Telegram Balina Alarmı" width="350" style="border-radius: 10px; box-shadow: 0 4px 15px rgba(0,0,0,0.5);"/>
</div>
<br>

---

## 📖 Proje Hakkında

**AI Trading Terminal**, piyasaları sizin yerinize aralıksız tarayan ve **"Kantitatif (Quant)"** verilere dayalı yatırım kararları almanızı sağlayan profesyonel bir ekosistemdir. Klasik indikatörleri sadece görsel olarak sunmakla kalmaz; arkaplanda kurduğu yapay zeka ve mantık süzgeçlerinden geçirerek **Puanlar (0-10 Skoru)** ve anında anlaşılır metinsel analizler üretir.

Bunun yanı sıra **Balina Radarı (Whale Radar)** teknolojisi ile hacimde yaşanan olağandışı patlamaları (%300 ve üzeri) anında tespit ederek **Telegram** üzerinden cep telefonunuza saniyesinde alarm olarak gönderir.

---

## ✨ Temel Özellikler

### 🔍 1. Canlı Balina Radarı (Whale Radar)
Sistem arka planda her 3 dakikada bir tüm havuzu (BIST ve Kripto) tarar. Bir varlığın 15 dakikalık grafiğinde hacim, son 20 periyodun ortalamasına göre **%300 (3 Kat)** oranında artış gösterirse:
- **Yön Tespiti:** Mumun kapanışına göre olayın `ALIM (Pump)` veya `SATIŞ (Dump)` olduğuna karar verir.
- **Telegram Entegrasyonu:** Akıllı tekrarlama filtresi ile aynı mum içinde sizi defalarca rahatsız etmeden telefonunuza 7/24 Telegram bildirimi yollar.

### 📈 2. Trend Kırılım Radarı (Breakout Detection)
Büyük oyuncuların (Smart Money) işleme girme noktası olan teknik direnç kırılımlarını "Günlük (1D)" periyotlarda tarar:
- **50 Günlük Ortalama (EMA50):** Fiyat, 50 günlük güçlü direnci hacimli kestiği an tespit edilir.
- **Bollinger Üst Bant Patlaması:** Fiyat sıkışıp üst bandı kırdığı an (sert yükseliş başlangıcı) yakalanır.
- Kırılım gerçekleştiğinde Telegram üzerinden "🚀 TREND KIRILIMI" başlığıyla sinyal verir.

### 🧠 3. Kantitatif Yapay Zeka Analizi
Her varlık için saniyeler içinde aşağıdaki indikatörleri harmanlar ve bir **Alım/Satım/Nötr Puanı** oluşturur:
- **Trend Tespiti:** EMA 50 & EMA 200 (Golden Cross / Death Cross analizi)
- **Momentum & Dönüşler:** RSI ve Stokastik Osilatör üzerinden aşırı alım/satım veya "Dipten Dönüş (Reversal)" tespitleri.
- **Baskı & Sıkışma:** MACD kesişimleri ve Bollinger Bantları sekmeleri.
- **Volatilite:** ATR (Average True Range) tabanlı kısa, orta ve uzun vade hedef fiyat tahminleri (Price Projections).

### 📰 4. Canlı Haber ve Fırsat Havuzu
- **Global Haber Akışı:** Yahoo Finance API ile hisselere ait en son gelişmeleri arayüze taşır.
- **Akıllı Tarayıcı (Scanner):** Hazır algoritma ile piyasadaki düzinelerce hisseyi tarar ve skoru yüksek, fırsat veren kağıtları ekranın sol panelinde "Fırsatlar" sekmesinde listeler.

---

## 🛠 Kullanılan Teknolojiler

Bu sistem modern ve hızlı bir mimariyle **iki parçalı (Backend & Frontend)** olarak tasarlanmıştır.

* **Veri ve Analiz (Backend):** Python, FastAPI, Pandas, Pandas-TA, YFinance
* **Kullanıcı Arayüzü (Frontend):** Next.js (React), TailwindCSS, Lucide Icons, Recharts
* **Bildirim & Canlı Servis:** Telegram Bot API, Render.com (Cloud Deployment)

---

## 🚀 Kurulum & Çalıştırma (Lokal)

Bu projeyi bilgisayarınızda çalıştırmak için aşağıdaki adımları izleyin.

### 1. Gereksinimler
- Python 3.10+
- Node.js 18+

### 2. Kurulum Adımları
```bash
# Repoyu klonlayın
git clone https://github.com/BakiErenEkinci/ai-trading-terminal.git
cd ai-trading-terminal

# Backend bağımlılıklarını kurun
cd ai-service
pip install -r requirements.txt

# Frontend bağımlılıklarını kurun
cd ../frontend
npm install
```

### 3. Telegram Ayarları (Opsiyonel)
Sistemin Telegram bildirimi göndermesi için `ai-service` klasörünün içine bir `.env` dosyası oluşturun ve şu bilgileri ekleyin:
```env
TELEGRAM_BOT_TOKEN=sizin_bot_token_numaraniz
TELEGRAM_CHAT_ID=sizin_chat_id_numaraniz
```

### 4. Çalıştırma
Projeyi masaüstündeki `start_terminal.bat` dosyasına çift tıklayarak tek seferde çalıştırabilir veya terminallerden ayrı ayrı başlatabilirsiniz:
- **Backend:** `uvicorn main:app --host 0.0.0.0 --port 8000`
- **Frontend:** `npm run dev`

---

## ☁️ Buluta Dağıtım (Render 7/24 Kesintisiz Sistem)

Eğer bilgisayarınız kapalıyken bile telefonunuza bildirim gelmesini istiyorsanız projeyi **Render.com**'a ücretsiz kurabilirsiniz.

1. Render.com'da yeni bir **Web Service** açın.
2. Bu GitHub deposunu bağlayın.
3. Ayarları şu şekilde girin:
   - **Root Directory:** `ai-service`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn main:app --host 0.0.0.0 --port 10000`
4. **Environment Variables** bölümüne şunları ekleyin:
   - `PYTHON_VERSION`: `3.11.9`
   - `TELEGRAM_BOT_TOKEN`: `...`
   - `TELEGRAM_CHAT_ID`: `...`
5. Kurulum bittikten sonra uygulamanın uyku moduna girmemesi için **UptimeRobot** ile sitenize 5 dakikada bir ping atabilirsiniz.

---
<div align="center">
<i>"Trend is your friend, but volume is your guide."</i>
<br><br>
<b>Geliştirici: Eren</b>
https://ai-trading-terminal-five.vercel.app/
</div>
