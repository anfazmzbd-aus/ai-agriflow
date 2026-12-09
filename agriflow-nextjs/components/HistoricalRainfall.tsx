"use client";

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
  const report = result?.report;
  return <section className="dry-spell-panel historical-panel" aria-labelledby="historical-title" aria-busy={pending}>
    <div className="dry-spell-heading"><div><span className="eyebrow">HISTORICAL OBSERVATIONS · OFFLINE</span>
      <h2 id="historical-title">Colombo historical precipitation</h2>
      <p>Inspect seven NOAA record dates from January 2020. Soil moisture is unavailable.</p></div>
      <button className="button" onClick={run} disabled={pending}>Load historical report</button></div>
    <p role={failed ? "alert" : "status"} aria-live="polite">{status}</p>
    {report && <div className="historical-result">
      <h3>{report.station_name} — {report.station}</h3>
      <p>NOAA record dates: {report.start_date} through {report.end_date} inclusive</p>
      <p className="historical-total">Total: {report.total_mm === null ? "Unavailable" : `${report.total_mm.toFixed(1)} mm`}</p>
      <p>Coverage: {report.coverage}/{report.expected_days} daily observations</p>
      <table><caption>Daily precipitation in millimetres (mm)</caption><thead><tr><th scope="col">NOAA date</th><th scope="col">mm</th></tr></thead>
        <tbody>{report.days.map(day => <tr key={day.date}><th scope="row">{day.date}</th>
          <td>{day.mm === null ? "Unavailable" : day.mm.toFixed(1)}</td></tr>)}</tbody></table>
      {report.issues.length > 0 && <ul>{report.issues.map(issue => <li key={issue}>{issue}</li>)}</ul>}
      <p>Measurement / quality flags: blank. Source flag: S. Observation time: not supplied.</p>
      <p>{report.citation}</p><p><a href={report.source_url}>NOAA NODD source</a> · <a href={report.terms_url}>CC0-1.0 distribution terms</a></p>
      <ul>{report.caveats.map(caveat => <li key={caveat}>{caveat}</li>)}</ul>
      <p>The older CDO notice differs from the selected NODD CC0 basis; see the packaged source manifest and operator guide.</p>
    </div>}
  </section>;
}
