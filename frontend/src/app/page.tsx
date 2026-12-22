'use client';

import { useState, useEffect } from 'react';
import { TradingChart } from '@/components/TradingChart';
import { Activity, TrendingUp, Zap, Search, Bot, Radar, Newspaper } from 'lucide-react';

const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_URL ||
  (process.env.NODE_ENV === 'development'
    ? 'http://localhost:8000'
    : 'https://ai-trading-terminal-mtzi.onrender.com')
).replace(/\/+$/, '');

const SYMBOL_REGEX = /^[A-Z0-9.\-^=]{1,15}$/;

export default function Home() {
  const [viewMode, setViewMode] = useState<'terminal' | 'scanner'>('terminal');
  const [symbolInput, setSymbolInput] = useState('THYAO.IS');
  const [currentSymbol, setCurrentSymbol] = useState('THYAO.IS');
  const [timeframe, setTimeframe] = useState('1Y');
  
  const [loading, setLoading] = useState(false);
  const [isWakingUp, setIsWakingUp] = useState(false);
  const [error, setError] = useState('');
  const [analysisData, setAnalysisData] = useState<any>(null);

  const [scannerLoading, setScannerLoading] = useState(false);
  const [scannerResults, setScannerResults] = useState<any[]>([]);

  // Balina Alarmı State'i
  const [whales, setWhales] = useState<any[]>([]);

  const fetchAnalysis = async (sym: string, tf: string) => {
    const cleanSymbol = sym.trim().toUpperCase();
    if (!SYMBOL_REGEX.test(cleanSymbol)) {
      setError('Geçersiz sembol formatı. Örn: THYAO.IS, AAPL, BTC-USD');
      return;
    }

    setLoading(true);
    setIsWakingUp(false);
    setError('');
    
    const wakeTimer = setTimeout(() => setIsWakingUp(true), 3000);

    try {
      const res = await fetch(
        `${API_BASE_URL}/api/analyze?symbol=${encodeURIComponent(cleanSymbol)}&timeframe=${encodeURIComponent(tf)}`
      );
      clearTimeout(wakeTimer);
      setIsWakingUp(false);
      
      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        throw new Error(errorData.detail || 'Hisse bulunamadı veya veri çekilemedi.');
      }
      const data = await res.json();
      setAnalysisData(data);
      setCurrentSymbol(cleanSymbol);
      setTimeframe(tf);
    } catch (err: any) {
      clearTimeout(wakeTimer);
      setIsWakingUp(false);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const runScanner = async () => {
    setViewMode('scanner');
    setScannerLoading(true);
    setIsWakingUp(false);
    
    const wakeTimer = setTimeout(() => setIsWakingUp(true), 3000);

    try {
      const res = await fetch(`${API_BASE_URL}/api/scan`);
      clearTimeout(wakeTimer);
      setIsWakingUp(false);
      
      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        throw new Error(errorData.detail || 'Tarama başarısız oldu.');
      }
      const data = await res.json();
      setScannerResults(data.opportunities || []);
    } catch (err: any) {
      clearTimeout(wakeTimer);
      setIsWakingUp(false);
      alert(err.message);
    } finally {
      setScannerLoading(false);
    }
  };

  const handleAnalyzeFromScanner = (sym: string) => {
    setSymbolInput(sym);
    setViewMode('terminal');
    fetchAnalysis(sym, '1Y');
  };

  useEffect(() => {
    fetchAnalysis(currentSymbol, timeframe);
  }, []);

  // Balina (Whale) Radar Arka Plan Sorgusu
  useEffect(() => {
    let isMounted = true;
    let timeoutId: NodeJS.Timeout;

    const checkWhales = async () => {
      if (!isMounted) return;
      try {
        const res = await fetch(`${API_BASE_URL}/api/whales`);
        if (res.ok) {
          const data = await res.json();
          if (isMounted && data?.whales && Array.isArray(data.whales)) {
            const newWhales = data.whales.filter((w: any) => w?.is_new);
            if (newWhales.length > 0) {
              setWhales(newWhales);
              if (timeoutId) clearTimeout(timeoutId);
              timeoutId = setTimeout(() => {
                if (isMounted) setWhales([]);
              }, 60000);
            }
          }
        }
      } catch (err) {
        console.error("Whale check failed", err);
      }
    };
    
    // Sayfa açıldığında 1 kez kontrol et
    checkWhales();
    
    // Ardından her 3 dakikada bir (180.000 ms) kontrol et
    const interval = setInterval(checkWhales, 180000);
    
    return () => {
      isMounted = false;
      clearInterval(interval);
      if (timeoutId) clearTimeout(timeoutId);
    };
  }, []);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (symbolInput.trim()) {
      setViewMode('terminal');
      fetchAnalysis(symbolInput.trim().toUpperCase(), timeframe);
    }
  };

  return (
    <div className="min-h-screen bg-[#09090b] text-zinc-100 flex flex-col p-4 gap-4 font-sans selection:bg-zinc-800">
      
      {/* Header */}
      <header className="flex flex-col md:flex-row items-start md:items-center justify-between border-b border-zinc-800 pb-4 gap-4">
        <div className="flex items-center justify-between w-full md:w-auto">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-green-500/20 flex items-center justify-center border border-green-500/50 cursor-pointer" onClick={() => setViewMode('terminal')}>
              <Zap className="w-4 h-4 text-green-400" />
            </div>
            <h1 className="text-xl font-bold tracking-tight cursor-pointer" onClick={() => setViewMode('terminal')}>
              AI Trading Terminal <span className="text-zinc-500 font-normal text-sm ml-2 hidden md:inline">MVP v2.0</span>
            </h1>
          </div>
          {/* Fırsat tarayıcı butonunu mobilde sağ üste alalım */}
          <button 
             onClick={runScanner}
             className="md:hidden flex items-center gap-2 bg-gradient-to-r from-green-600 to-green-500 hover:from-green-500 hover:to-green-400 text-white px-3 py-1.5 rounded-md transition-all shadow-[0_0_15px_rgba(34,197,94,0.3)] text-xs"
           >
             <Radar className="w-3 h-3" />
             Tarayıcı
           </button>
        </div>
        <div className="flex flex-col md:flex-row gap-4 text-sm font-medium items-center w-full md:w-auto">
           <button 
             onClick={runScanner}
             className="hidden md:flex items-center gap-2 bg-gradient-to-r from-green-600 to-green-500 hover:from-green-500 hover:to-green-400 text-white px-4 py-1.5 rounded-md transition-all shadow-[0_0_15px_rgba(34,197,94,0.3)]"
           >
             <Radar className="w-4 h-4" />
             Fırsat Tarayıcı
           </button>
           
           <form onSubmit={handleSearch} className="flex items-center gap-2 bg-zinc-900 border border-zinc-700 rounded-md overflow-hidden focus-within:border-green-500 transition-colors w-full md:w-auto md:ml-4">
              <input 
                type="text" 
                value={symbolInput}
                maxLength={15}
                onChange={(e) => setSymbolInput(e.target.value)}
                placeholder="Örn: AAPL, BTC-USD, THYAO.IS" 
                className="bg-transparent border-none outline-none px-3 py-1.5 text-zinc-100 placeholder:text-zinc-500 w-full md:w-64"
              />
              <button type="submit" className="px-3 text-zinc-400 hover:text-zinc-100" disabled={loading}>
                <Search className="w-4 h-4" />
              </button>
           </form>
           <div className="hidden lg:flex items-center gap-2 px-3 py-1.5 rounded-md bg-zinc-900 border border-zinc-800">
            <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></span>
            Veri Kaynağı: <span className="text-zinc-400">Yahoo Finance</span>
          </div>
        </div>
      </header>

      {/* Main Content Area */}
      <main className="flex-1 min-h-[600px]">
        {viewMode === 'scanner' ? (
          /* SCANNER EKRANI */
          <div className="w-full flex flex-col gap-4 animate-in fade-in zoom-in-95 duration-300">
             <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-6 shadow-lg">
                <h2 className="text-2xl font-bold text-zinc-100 mb-2 flex items-center gap-2">
                  <Radar className="w-6 h-6 text-green-400" />
                  Akıllı Piyasa Tarayıcısı (Opportunity Scanner)
                </h2>
                <p className="text-zinc-400 text-sm mb-6">
                  Arka plan algoritması; piyasadaki hisselerin <strong>Trend (EMA), Momentum (MACD), Volatilite (Bollinger) ve Hacim</strong> verilerini 1 yıllık geriye dönük tarayarak, en yüksek algoritmik <strong>Fırsat Skoruna (0-10)</strong> sahip olan hisseleri listeler. Hissenin neden listeye girdiğini kartların üzerinden inceleyebilirsiniz.
                </p>
                
                {scannerLoading ? (
                   <div className="w-full h-64 flex flex-col items-center justify-center text-zinc-400">
                      <Radar className="w-12 h-12 text-green-500 animate-ping mb-4" />
                      <div>Piyasa Taranıyor (BIST & Kripto)... Lütfen bekleyin.</div>
                      {isWakingUp && (
                        <div className="mt-4 text-yellow-500 text-sm animate-pulse bg-yellow-500/10 px-4 py-2 rounded-lg border border-yellow-500/20 text-center">
                          Ücretsiz bulut sunucusu (Render) uykudan uyanıyor...<br/>
                          Bu işlem ilk girişte yaklaşık <strong>1-2 dakika</strong> sürebilir, lütfen ekranı kapatmayın.
                        </div>
                      )}
                   </div>
                ) : scannerResults.length > 0 ? (
                   <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                      {scannerResults.map((item, idx) => (
                         <div key={idx} className="bg-zinc-900 border border-zinc-700 rounded-lg p-4 flex flex-col gap-3 hover:border-green-500/50 transition-colors">
                            <div className="flex justify-between items-start">
                               <div className="flex flex-col">
                                 <span className="text-xl font-bold text-zinc-100">{item.symbol}</span>
                                 {item.is_katilim && (
                                   <span className="text-[10px] bg-green-900/40 text-green-400 px-2 py-0.5 rounded-full border border-green-800 mt-1 self-start">
                                     Katılım Endeksi
                                   </span>
                                 )}
                               </div>
                               <span className="font-mono text-lg text-zinc-300">{item.price}</span>
                            </div>
                            
                            <div className="flex flex-col gap-2 mt-1">
                               <div className="flex justify-between items-center bg-zinc-950 p-2 rounded border border-zinc-800/30">
                                  <span className="text-xs text-zinc-400">Fırsat Skoru</span>
                                  <span className="font-mono font-bold text-green-400 text-lg">{item.score}<span className="text-xs text-zinc-500">/10</span></span>
                               </div>
                               <div className="bg-zinc-950 p-2 rounded border border-zinc-800/50">
                                  <div className="text-[10px] text-zinc-500 uppercase tracking-wider mb-1">Neden Fırsat?</div>
                                  <div className="text-xs text-zinc-300 leading-tight font-medium">{item.reason}</div>
                               </div>
                               <div className="flex justify-between px-1 mt-1 text-[10px] text-zinc-500">
                                  <span>Hacim: <span className="text-zinc-300">{item.volume_ratio}x</span></span>
                                  <span>RSI: <span className="text-zinc-300">{item.rsi}</span></span>
                               </div>
                            </div>
                            
                            <button 
                               onClick={() => handleAnalyzeFromScanner(item.symbol)}
                               className="mt-2 w-full bg-zinc-800 hover:bg-zinc-700 text-zinc-200 py-2 rounded transition-colors text-sm font-semibold flex items-center justify-center gap-2"
                            >
                               <Bot className="w-4 h-4" /> Detaylı AI Analizi
                            </button>
                         </div>
                      ))}
                   </div>
                ) : (
                   <div className="w-full p-8 border border-dashed border-zinc-700 rounded-lg flex flex-col items-center justify-center text-zinc-500">
                      <TrendingUp className="w-12 h-12 mb-2 opacity-20" />
                      <p>Şu anda algoritma kriterlerine (Aşırı satım + Yüksek hacim) uyan bir fırsat bulunamadı.</p>
                   </div>
                )}
             </div>
          </div>
        ) : (
          /* TERMINAL EKRANI */
          <div className="flex flex-col lg:grid lg:grid-cols-12 gap-4">
            
            {/* Left Panel: Watchlist */}
            <div className="lg:col-span-3 flex flex-col gap-4 order-2 lg:order-1">
              <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-4 shadow-lg flex-1">
                <h2 className="font-semibold text-zinc-100 mb-4 flex items-center gap-2">
                  <Activity className="w-4 h-4 text-zinc-400" />
                  Örnek Ticker Formatları
                </h2>
                <div className="flex flex-col gap-2 text-sm text-zinc-400">
                  <div className="p-2 bg-zinc-900 rounded border border-zinc-800 hover:bg-zinc-800 transition-colors cursor-pointer" onClick={() => setSymbolInput('THYAO.IS')}>
                    <span className="text-zinc-200 font-semibold">BIST:</span> THYAO.IS, KCHOL.IS
                  </div>
                  <div className="p-2 bg-zinc-900 rounded border border-zinc-800 hover:bg-zinc-800 transition-colors cursor-pointer" onClick={() => setSymbolInput('AAPL')}>
                    <span className="text-zinc-200 font-semibold">ABD:</span> AAPL, TSLA, NVDA
                  </div>
                  <div className="p-2 bg-zinc-900 rounded border border-zinc-800 hover:bg-zinc-800 transition-colors cursor-pointer" onClick={() => setSymbolInput('BTC-USD')}>
                    <span className="text-zinc-200 font-semibold">Kripto:</span> BTC-USD, ETH-USD
                  </div>
                </div>
                {error && (
                  <div className="mt-4 p-3 bg-red-500/20 border border-red-500/50 text-red-400 rounded-md text-sm">
                    {error}
                  </div>
                )}
              </div>
            </div>

            {/* Center Panel: Chart */}
            <div className="lg:col-span-6 flex flex-col gap-4 order-1 lg:order-2">
              <div className="flex items-center justify-between bg-zinc-950 border border-zinc-800 rounded-lg p-2 shadow-lg">
                 <div className="flex gap-1">
                    {['1G', '1H', '1A', '1Y', '5Y'].map((tf) => (
                       <button 
                         key={tf}
                         onClick={() => fetchAnalysis(currentSymbol, tf)}
                         className={`px-4 py-1.5 rounded text-sm font-semibold transition-colors ${
                            timeframe === tf 
                               ? 'bg-zinc-800 text-zinc-100 border border-zinc-700' 
                               : 'text-zinc-400 hover:bg-zinc-900 hover:text-zinc-200'
                         }`}
                       >
                         {tf}
                       </button>
                    ))}
                 </div>
                 {loading && <div className="text-xs text-zinc-500 pr-2 animate-pulse">Veri Çekiliyor...</div>}
              </div>

              <div className="h-[350px] lg:h-[500px] w-full relative rounded-lg">
                 {loading && !analysisData ? (
                    <div className="w-full h-full flex flex-col items-center justify-center bg-zinc-950 border border-zinc-800 rounded-lg p-6">
                       <div className="animate-spin w-8 h-8 border-4 border-green-500 border-t-transparent rounded-full mb-4"></div>
                       {isWakingUp && (
                         <div className="text-yellow-500 text-sm animate-pulse bg-yellow-500/10 px-4 py-2 rounded-lg border border-yellow-500/20 text-center max-w-sm">
                           Sunucu uykudan uyanıyor... Bu işlem yaklaşık <strong>1-2 dakika</strong> sürebilir, lütfen bekleyin.
                         </div>
                       )}
                    </div>
                 ) : analysisData ? (
                    <TradingChart symbol={currentSymbol} data={analysisData.chart_data} timeframe={timeframe} />
                 ) : (
                    <div className="w-full h-full flex items-center justify-center bg-zinc-950 border border-zinc-800 rounded-lg text-zinc-500">
                       Lütfen bir hisse senedi aratın...
                    </div>
                 )}
              </div>
              
              <div className="flex-1 bg-zinc-950 border border-zinc-800 rounded-lg p-4 shadow-lg">
                <h2 className="font-semibold text-zinc-100 mb-4 flex items-center gap-2">
                  <TrendingUp className="w-4 h-4 text-zinc-400" />
                  Teknik Göstergeler ({timeframe})
                </h2>
                <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                  <div className="bg-zinc-900/50 p-3 rounded border border-zinc-800/50 text-center">
                    <div className="text-xs text-zinc-400 mb-1">Fiyat</div>
                    <div className="text-lg font-mono text-zinc-200">{analysisData ? analysisData.current_price : '-'}</div>
                  </div>
                  <div className="bg-zinc-900/50 p-3 rounded border border-zinc-800/50 text-center">
                    <div className="text-xs text-zinc-400 mb-1">RSI (14)</div>
                    <div className="text-lg font-mono text-zinc-200">{analysisData ? analysisData.indicators.rsi ?? '-' : '-'}</div>
                  </div>
                  <div className="bg-zinc-900/50 p-3 rounded border border-zinc-800/50 text-center">
                    <div className="text-xs text-zinc-400 mb-1">Volatilite (ATR)</div>
                    <div className="text-lg font-mono text-zinc-200">{analysisData ? analysisData.indicators.atr ?? '-' : '-'}</div>
                  </div>
                  <div className="bg-zinc-900/50 p-3 rounded border border-zinc-800/50 text-center">
                    <div className="text-xs text-zinc-400 mb-1">Bollinger (Alt-Üst)</div>
                    <div className="text-sm font-mono text-zinc-200 mt-1">{analysisData ? `${analysisData.indicators.bb_lower ?? '-'} / ${analysisData.indicators.bb_upper ?? '-'}` : '-'}</div>
                  </div>
                </div>
              </div>

              {/* Haberler Paneli */}
              <div className="flex-1 bg-zinc-950 border border-zinc-800 rounded-lg p-4 shadow-lg">
                <h2 className="font-semibold text-zinc-100 mb-4 flex items-center gap-2">
                  <Newspaper className="w-4 h-4 text-zinc-400" />
                  Son Haberler
                </h2>
                <div className="flex flex-col gap-2 max-h-[250px] overflow-y-auto custom-scrollbar">
                  {analysisData?.news && analysisData.news.length > 0 ? (
                    analysisData.news.map((n: any, idx: number) => {
                      const safeHref = typeof n.link === 'string' && /^https?:\/\//i.test(n.link) ? n.link : undefined;
                      return safeHref ? (
                        <a key={idx} href={safeHref} target="_blank" rel="noopener noreferrer" className="block p-3 bg-zinc-900/50 hover:bg-zinc-800/80 rounded border border-zinc-800/50 transition-colors">
                          <div className="text-sm font-medium text-blue-400 hover:underline">{n.title}</div>
                          <div className="text-xs text-zinc-500 mt-1">{n.publisher}</div>
                        </a>
                      ) : (
                        <div key={idx} className="block p-3 bg-zinc-900/50 rounded border border-zinc-800/50">
                          <div className="text-sm font-medium text-zinc-200">{n.title}</div>
                          <div className="text-xs text-zinc-500 mt-1">{n.publisher}</div>
                        </div>
                      );
                    })
                  ) : (
                    <div className="text-sm text-zinc-500 italic p-3 bg-zinc-900/30 rounded border border-zinc-800/30 text-center">
                      Bu hisse için Yahoo Finance'te güncel haber bulunamadı.
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Right Panel: AI Asistan */}
            <div className="lg:col-span-3 flex flex-col gap-4 overflow-y-auto max-h-none lg:max-h-[calc(100vh-100px)] custom-scrollbar order-3">
              <div className="bg-gradient-to-br from-zinc-900 to-zinc-950 border border-zinc-800 rounded-lg p-5 shadow-lg relative overflow-hidden group flex-none">
                <div className="absolute top-0 right-0 p-4 opacity-5 group-hover:opacity-10 transition-opacity">
                  <Bot className="w-48 h-48 text-zinc-100" />
                </div>
                
                <h2 className="font-semibold text-zinc-100 mb-4 flex items-center gap-2">
                  <Bot className="w-5 h-5 text-green-400" />
                  Quant AI Analizi
                </h2>
                
                {loading ? (
                   <div className="text-zinc-500 text-sm animate-pulse">Analiz ediliyor... Lütfen bekleyin.</div>
                ) : analysisData ? (
                   <div className="flex flex-col gap-4 z-10 relative">
                      <div>
                        <div className="text-xs text-zinc-400 uppercase tracking-wider mb-1">Algoritmik Skor</div>
                        <div className="text-3xl font-bold font-mono text-green-400 mb-1">{analysisData.analysis.score}<span className="text-lg text-zinc-500">/10</span></div>
                        <p className="text-sm text-zinc-300 font-medium">{analysisData.analysis.summary}</p>
                      </div>
                      
                      <div className="bg-zinc-900/80 p-3 rounded border border-zinc-800 shadow-md transition-colors hover:border-green-500/50">
                        <div className="text-xs text-zinc-400 uppercase tracking-wider mb-1 text-green-500">Kısa Vade</div>
                        <p className="text-sm text-zinc-300 leading-relaxed mb-3">{analysisData.analysis.details.short_term}</p>
                        <div className="flex items-center justify-between text-xs border-t border-zinc-800/80 pt-3">
                          <span className="text-zinc-400 font-medium">Hedef Aralık:</span>
                          <span className="font-mono text-green-400 bg-green-500/10 border border-green-500/20 px-2 py-1 rounded">
                            {analysisData.analysis.price_targets.short_term.low} - {analysisData.analysis.price_targets.short_term.high}
                          </span>
                        </div>
                      </div>

                      <div className="bg-zinc-900/80 p-3 rounded border border-zinc-800 shadow-md transition-colors hover:border-yellow-500/50">
                        <div className="text-xs text-zinc-400 uppercase tracking-wider mb-1 text-yellow-500">Orta Vade</div>
                        <p className="text-sm text-zinc-300 leading-relaxed mb-3">{analysisData.analysis.details.mid_term}</p>
                        <div className="flex items-center justify-between text-xs border-t border-zinc-800/80 pt-3">
                          <span className="text-zinc-400 font-medium">Hedef Aralık:</span>
                          <span className="font-mono text-yellow-400 bg-yellow-500/10 border border-yellow-500/20 px-2 py-1 rounded">
                            {analysisData.analysis.price_targets.mid_term.low} - {analysisData.analysis.price_targets.mid_term.high}
                          </span>
                        </div>
                      </div>

                      <div className="bg-zinc-900/80 p-3 rounded border border-zinc-800 shadow-md transition-colors hover:border-blue-500/50">
                        <div className="text-xs text-zinc-400 uppercase tracking-wider mb-1 text-blue-500">Uzun Vade</div>
                        <p className="text-sm text-zinc-300 leading-relaxed mb-3">{analysisData.analysis.details.long_term}</p>
                        <div className="flex items-center justify-between text-xs border-t border-zinc-800/80 pt-3">
                          <span className="text-zinc-400 font-medium">Hedef Aralık:</span>
                          <span className="font-mono text-blue-400 bg-blue-500/10 border border-blue-500/20 px-2 py-1 rounded">
                            {analysisData.analysis.price_targets.long_term.low} - {analysisData.analysis.price_targets.long_term.high}
                          </span>
                        </div>
                      </div>
                      
                      <div className="text-[10px] text-zinc-500 mt-2 text-center italic bg-zinc-950 p-2 rounded border border-zinc-900">
                        * Yatırım tavsiyesi değildir. Hedef fiyatlar matematiksel volatilite hesaplamalarına dayanan tahminlerdir.
                      </div>
                   </div>
                ) : (
                   <div className="text-zinc-500 text-sm">Hisse senedi seçildiğinde analiz burada görünecektir.</div>
                )}
              </div>
            </div>
            
          </div>
        )}
      </main>

      {/* Whale Alerts Toast (Balina Alarmları) */}
      <div className="fixed bottom-4 right-4 lg:bottom-6 lg:right-6 flex flex-col gap-3 z-50 pointer-events-none w-[90vw] lg:w-auto lg:max-w-sm">
        {whales.map((whale, idx) => (
          <div 
            key={idx} 
            className={`pointer-events-auto animate-in slide-in-from-right-8 fade-in duration-500 flex items-start gap-3 p-4 rounded-lg border shadow-2xl cursor-pointer hover:scale-105 transition-transform backdrop-blur-md ${
              whale.direction === 'pump' 
                ? 'bg-green-950/90 border-green-500/50 shadow-green-900/20' 
                : 'bg-red-950/90 border-red-500/50 shadow-red-900/20'
            }`}
            onClick={() => handleAnalyzeFromScanner(whale.symbol)}
          >
            <div className="text-3xl mt-1">
              {whale.direction === 'pump' ? '🐳' : '🩸'}
            </div>
            <div>
              <div className={`text-xs font-bold uppercase tracking-widest flex items-center gap-1 ${whale.direction === 'pump' ? 'text-green-400' : 'text-red-400'}`}>
                <span className="w-2 h-2 rounded-full bg-current animate-ping"></span>
                {whale.direction === 'pump' ? 'ALIM BALİNASI!' : 'SATIŞ BALİNASI!'}
              </div>
              <div className="text-zinc-100 font-semibold mt-1 text-lg">
                {whale.symbol} <span className="text-zinc-400 text-sm ml-1 font-normal">@{whale.time}</span>
              </div>
              <div className="text-xs text-zinc-300 mt-1">
                Son 15 dakikada hacim <strong className={whale.direction === 'pump' ? 'text-green-400' : 'text-red-400'}>%{Math.round(whale.ratio * 100)}</strong> patladı!
              </div>
            </div>
          </div>
        ))}
      </div>

    </div>
  );
}
