import type { HistoricalResult } from "../lib/historical-result";

/** Shared presentation keeps the original dated rows, attribution and caveats. */
export default function HistoricalReport({ report }: { report: HistoricalResult["report"] }) {
  return (<div className="historical-result">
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
    </div>);
}
