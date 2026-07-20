const WebSocket = require('ws');

// 1. Yerel WebSocket Sunucusu (Frontend'in bağlanacağı yer)
const wss = new WebSocket.Server({ port: 8080 });

console.log('Yerel WebSocket sunucusu 8080 portunda dinleniyor...');

const clients = new Set();

wss.on('connection', (ws) => {
    console.log('Yeni bir istemci bağlandı!');
    clients.add(ws);

    ws.on('close', () => {
        console.log('İstemci bağlantısı koptu.');
        clients.delete(ws);
    });
});

// 2. Binance WebSocket Bağlantısı (Canlı veri kaynağı)
// BTC/USDT 1 dakikalık mum grafiği (kline) verisi
const binanceWs = new WebSocket('wss://stream.binance.com:9443/ws/btcusdt@kline_1m');

binanceWs.on('open', () => {
    console.log('Binance canlı veri akışına bağlanıldı.');
});

binanceWs.on('message', (data) => {
    try {
        const parsedData = JSON.parse(data);
        const kline = parsedData.k;
        
        // Frontend'in Lightweight Charts için anlayacağı formata dönüştürüyoruz
        const chartData = {
            time: kline.t / 1000, // Lightweight Charts saniye bazlı Unix timestamp bekler
            open: parseFloat(kline.o),
            high: parseFloat(kline.h),
            low: parseFloat(kline.l),
            close: parseFloat(kline.c),
            isFinal: kline.x, // Mum kapandı mı?
        };

        // Bağlı olan tüm yerel istemcilere gönder
        for (const client of clients) {
            if (client.readyState === WebSocket.OPEN) {
                client.send(JSON.stringify(chartData));
            }
        }
    } catch (err) {
        console.error('Veri işlenirken hata oluştu:', err);
    }
});

binanceWs.on('error', (err) => {
    console.error('Binance WS Hatası:', err);
});
