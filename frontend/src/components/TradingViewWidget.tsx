import { useEffect, useRef } from "react";

/**
 * Embeds the TradingView Advanced Chart widget. Deriv synthetic indices are not
 * listed on TradingView, so this defaults to a comparable proxy symbol for the
 * UI; the native lightweight-charts panel renders the real Deriv candle data.
 */
export default function TradingViewWidget({ symbol = "FX:EURUSD" }: { symbol?: string }) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!ref.current) return;
    ref.current.innerHTML = "";
    const script = document.createElement("script");
    script.src =
      "https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js";
    script.async = true;
    script.innerHTML = JSON.stringify({
      autosize: true,
      symbol,
      interval: "5",
      timezone: "Etc/UTC",
      theme: "dark",
      style: "1",
      locale: "en",
      hide_top_toolbar: false,
      allow_symbol_change: true,
      backgroundColor: "rgba(2, 6, 23, 1)",
    });
    ref.current.appendChild(script);
  }, [symbol]);

  return (
    <div className="h-[360px] w-full overflow-hidden rounded-lg">
      <div ref={ref} className="tradingview-widget-container h-full w-full" />
    </div>
  );
}
