'use client';

import React, { useEffect, useRef } from 'react';
import { createChart, ColorType, IChartApi, ISeriesApi } from 'lightweight-charts';
import { Activity } from 'lucide-react';

export function TradingChart({ symbol, data, timeframe }: { symbol: string, data: any[], timeframe: string }) {
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);

  useEffect(() => {
    if (!chartContainerRef.current || !data || data.length === 0) return;

    const chart = createChart(chartContainerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: '#09090b' },
        textColor: '#a1a1aa',
      },
      grid: {
        vertLines: { color: '#27272a' },
        horzLines: { color: '#27272a' },
      },
      width: chartContainerRef.current.clientWidth,
      height: 500,
      timeScale: {
        timeVisible: true,
        borderVisible: false,
      },
      rightPriceScale: {
        borderVisible: false,
      }
    });

    chartRef.current = chart;

    // Hacim (Volume) Serisi
    const volumeSeries = chart.addHistogramSeries({
        color: '#26a69a',
        priceFormat: {
            type: 'volume',
        },
        priceScaleId: '', // Bu seriyi ana fiyattan ayırır
    });
    
    // Hacim barları grafiğin en alt %20'sinde yer alır
    chart.priceScale('').applyOptions({
        scaleMargins: {
            top: 0.8,
            bottom: 0,
        },
    });

    // Mum Serisi
    const candlestickSeries = chart.addCandlestickSeries({
      upColor: '#22c55e',
      downColor: '#ef4444',
      borderVisible: false,
      wickUpColor: '#22c55e',
      wickDownColor: '#ef4444',
    });

    // Veriyi formatlayarak serilere aktar
    const candleData = data.map(item => ({
        time: item.time,
        open: item.open,
        high: item.high,
        low: item.low,
        close: item.close
    }));

    const volData = data.map(item => ({
        time: item.time,
        value: item.volume,
        color: item.close > item.open ? 'rgba(34, 197, 94, 0.4)' : 'rgba(239, 68, 68, 0.4)'
    }));

    candlestickSeries.setData(candleData);
    volumeSeries.setData(volData);

    // Grafiği ekrana tam sığdır ki okunabilirliği artsın!
    chart.timeScale().fitContent();

    const handleResize = () => {
      if (chartContainerRef.current) {
        chart.applyOptions({ width: chartContainerRef.current.clientWidth });
      }
    };

    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      chart.remove();
    };
  }, [data]);

  return (
    <div className="w-full h-full flex flex-col bg-zinc-950 border border-zinc-800 rounded-lg overflow-hidden shadow-lg">
      <div className="p-4 border-b border-zinc-800 flex justify-between items-center bg-zinc-900/50">
        <h2 className="text-zinc-100 font-semibold flex items-center gap-2">
          {symbol}
          <span className="text-xs px-2 py-0.5 bg-green-500/20 text-green-400 rounded flex items-center gap-1">
             Tarihsel Veri (AI Analizi)
          </span>
        </h2>
        <div className="text-sm text-zinc-400 flex items-center gap-2 font-medium">
           <Activity className="w-4 h-4" />
           Periyot: {timeframe}
        </div>
      </div>
      <div ref={chartContainerRef} className="flex-1 w-full" />
    </div>
  );
}
