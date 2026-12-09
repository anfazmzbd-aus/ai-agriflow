export type HistoricalResult = {
  schema_version: 1; status: "success" | "incomplete";
  workflow: "agriflow.historical_rainfall"; execution: "langgraph"; data_mode: "historical";
  report: {
    station: "CEM00043466"; station_name: "COLOMBO"; units: "mm";
    start_date: "2020-01-01"; end_date: "2020-01-07";
    coverage: number; expected_days: 7; total_tenths_mm: number | null; total_mm: number | null;
    days: { date: string; tenths_mm: number | null; mm: number | null }[];
    issues: string[]; citation: string; caveats: string[];
    measurement_flag: ""; quality_flag: ""; source_flag: "S";
    observation_time: null; soil_moisture: null;
    source_url: string; terms_url: string; license: "CC0-1.0";
  };
};
const record = (v: unknown): v is Record<string, unknown> =>
  !!v && typeof v === "object" && !Array.isArray(v);
const strings = (v: unknown): v is string[] => Array.isArray(v) && v.every(x => typeof x === "string");
const amount = (v: unknown): v is number => typeof v === "number" && Number.isSafeInteger(v) && v >= 0;

/** Validate dated rows and their sum before rendering either complete or incomplete data. */
export function isHistoricalResult(value: unknown): value is HistoricalResult {
  if (!record(value) || value.schema_version !== 1 ||
      !["success", "incomplete"].includes(String(value.status)) ||
      value.workflow !== "agriflow.historical_rainfall" || value.execution !== "langgraph" ||
      value.data_mode !== "historical" || !record(value.report)) return false;
  const r = value.report;
  if (r.station !== "CEM00043466" || r.station_name !== "COLOMBO" || r.units !== "mm" ||
      r.start_date !== "2020-01-01" || r.end_date !== "2020-01-07" || r.expected_days !== 7 ||
      !amount(r.coverage) || r.coverage > 7 || !Array.isArray(r.days) || r.days.length !== 7 ||
      !strings(r.issues) || !strings(r.caveats) || !r.caveats.length || typeof r.citation !== "string" ||
      !r.citation.includes("10.7289/V5D21VHZ") || r.measurement_flag !== "" || r.quality_flag !== "" ||
      r.source_flag !== "S" || r.observation_time !== null || r.soil_moisture !== null ||
      r.source_url !== "https://noaa-ghcn-pds.s3.amazonaws.com/csv/by_station/CEM00043466.csv" ||
      r.terms_url !== "https://registry.opendata.aws/noaa-ghcn/" || r.license !== "CC0-1.0") return false;
  let count = 0, sum = 0;
  for (const [i, day] of r.days.entries()) {
    if (!record(day) || day.date !== `2020-01-0${i + 1}`) return false;
    if (day.tenths_mm === null && day.mm === null) continue;
    if (!amount(day.tenths_mm) || day.mm !== day.tenths_mm / 10) return false;
    count++; sum += day.tenths_mm;
  }
  if (count !== r.coverage || !Number.isSafeInteger(sum)) return false;
  return value.status === "success"
    ? count === 7 && r.issues.length === 0 && r.total_tenths_mm === sum && r.total_mm === sum / 10
    : r.issues.length > 0 && r.total_mm === null && r.total_tenths_mm === null;
}
