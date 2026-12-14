"use client";

import HistoricalReport from "./HistoricalReport";
import { useRef, useState } from "react";
import { isHistoricalResult, type HistoricalResult } from "../lib/historical-result";

export default function HistoricalRainfall() {
  const inFlight = useRef(false);
  const [pending, setPending] = useState(false);
  const [result, setResult] = useState<HistoricalResult | null>(null);
  const [status, setStatus] = useState("");
  const [failed, setFailed] = useState(false);
  async function run() {
    if (inFlight.current) return;
    inFlight.current = true; setPending(true); setResult(null); setFailed(false);
    setStatus("Loading historical observations…");
    try {
      const response = await fetch("/api/reports/colombo", { method: "POST", cache: "no-store" });
      if (response.status === 409) { setFailed(true); setStatus("A report or briefing is already running. Try again."); return; }
      if (response.status === 504) { setFailed(true); setStatus("The historical report timed out. Please try again."); return; }
      if (response.status !== 200) throw new Error("The historical report could not be completed. Please try again.");
      const data: unknown = await response.json();
      if (!isHistoricalResult(data)) throw new Error("The historical report could not be completed. Please try again.");
      setResult(data);
      setStatus(data.status === "success" ? "Historical report complete." : "Incomplete observation window; total unavailable.");
    } catch {
      setFailed(true);
      setStatus("The historical report could not be completed. Please try again.");
    } finally { inFlight.current = false; setPending(false); }
  }
  return <section className="dry-spell-panel historical-panel" aria-labelledby="historical-title" aria-busy={pending}>
    <div className="dry-spell-heading"><div><span className="eyebrow">HISTORICAL OBSERVATIONS · OFFLINE</span>
      <h2 id="historical-title">Colombo historical precipitation</h2>
      <p>Inspect seven NOAA record dates from January 2020. Soil moisture is unavailable.</p></div>
      <button className="button" onClick={run} disabled={pending}>Load historical report</button></div>
    <p role={failed ? "alert" : "status"} aria-live="polite">{status}</p>
    {result && <HistoricalReport report={result.report}/>}
  </section>;
}
