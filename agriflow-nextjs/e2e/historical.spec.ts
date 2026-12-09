import type { HistoricalResult } from "../lib/historical-result";
import { test, expect, type Request } from "@playwright/test";
const endpoint = "/api/reports/colombo";
const sample = {"schema_version": 1, "status": "success", "workflow": "agriflow.historical_rainfall", "execution": "langgraph", "data_mode": "historical", "report": {"station": "CEM00043466", "station_name": "COLOMBO", "units": "mm", "start_date": "2020-01-01", "end_date": "2020-01-07", "coverage": 7, "expected_days": 7, "total_tenths_mm": 1141, "total_mm": 114.1, "days": [{"date": "2020-01-01", "tenths_mm": 0, "mm": 0.0}, {"date": "2020-01-02", "tenths_mm": 0, "mm": 0.0}, {"date": "2020-01-03", "tenths_mm": 1123, "mm": 112.3}, {"date": "2020-01-04", "tenths_mm": 0, "mm": 0.0}, {"date": "2020-01-05", "tenths_mm": 18, "mm": 1.8}, {"date": "2020-01-06", "tenths_mm": 0, "mm": 0.0}, {"date": "2020-01-07", "tenths_mm": 0, "mm": 0.0}], "issues": [], "citation": "Menne et al. (2012), GHCN-Daily Version 3. https://doi.org/10.7289/V5D21VHZ", "caveats": ["Historical NOAA record dates; not a forecast.", "GSOD/GTS reports may differ from true daily observations.", "Observation time was not supplied. Soil moisture is unavailable."], "measurement_flag": "", "quality_flag": "", "source_flag": "S", "observation_time": null, "soil_moisture": null, "source_url": "https://noaa-ghcn-pds.s3.amazonaws.com/csv/by_station/CEM00043466.csv", "terms_url": "https://registry.opendata.aws/noaa-ghcn/", "license": "CC0-1.0"}};
test("real Python historical: one 390 px click shows seven exact dates and 114.1 mm", async ({ page }, info) => {
  await page.route("**/*", route => new URL(route.request().url()).hostname === "127.0.0.1" ? route.continue() : route.abort());
  await page.setViewportSize({ width:390, height:844 });
  const requests: Request[] = [];
  page.on("request", r => { if (new URL(r.url()).pathname === endpoint) requests.push(r); });
  await page.goto("/dashboard", { waitUntil:"networkidle" });
  const panel = page.getByRole("region", { name:"Colombo historical precipitation", exact:true });
  expect(requests).toHaveLength(0);
  const responsePromise = page.waitForResponse(r => new URL(r.url()).pathname === endpoint);
  await panel.getByRole("button", { name:"Load historical report" }).click();
  const response = await responsePromise;
  expect(response.status()).toBe(200);
  const data = await response.json();
  expect(data.execution).toBe("langgraph"); expect(data.data_mode).toBe("historical");
  expect(data.report.total_tenths_mm).toBe(1141); expect(data.report.total_mm).toBe(114.1);
  expect(data.report.days).toEqual(sample.report.days);
  await expect(panel.getByRole("status")).toHaveText("Historical report complete.");
  await expect(panel.locator("h3")).toHaveText("COLOMBO — CEM00043466");
  await expect(panel.locator(".historical-total")).toHaveText("Total: 114.1 mm");
  await expect(panel).toContainText("Coverage: 7/7 daily observations");
  for (const [i, value] of ["0.0","0.0","112.3","0.0","1.8","0.0","0.0"].entries()) {
    await expect(panel.locator("tbody tr").nth(i)).toHaveText(`2020-01-0${i+1}${value}`);
  }
  await expect(panel).toContainText(data.report.citation);
  await expect(panel).toContainText("GSOD"); await expect(panel).toContainText("Observation time was not supplied");
  expect(requests).toHaveLength(1); expect(requests[0].method()).toBe("POST");
  expect(new URL(requests[0].url()).search).toBe(""); expect(requests[0].postDataBuffer()?.length ?? 0).toBe(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect(await panel.evaluate(e => e.scrollWidth <= e.clientWidth)).toBe(true);
  await info.attach("historical-first-real-time", { body:JSON.stringify({ utc:new Date().toISOString(), total_mm:114.1 }), contentType:"application/json" });
  await panel.screenshot({ path:info.outputPath("historical-390.png") });
});

test("historical incomplete, execution failure and explicit recovery", async ({ page }) => {
  const incomplete = structuredClone(sample) as HistoricalResult;
  incomplete.status = "incomplete"; incomplete.report.coverage = 6;
  incomplete.report.days[2].mm = null; incomplete.report.days[2].tenths_mm = null;
  incomplete.report.total_mm = null; incomplete.report.total_tenths_mm = null;
  incomplete.report.issues = ["2020-01-03: missing observation"];
  let calls = 0;
  await page.route(`**${endpoint}`, async route => {
    calls++;
    if (calls === 2) return route.fulfill({ status:502, json:{ status:"error", message:"private" } });
    return route.fulfill({ json:calls === 1 ? incomplete : sample });
  });
  await page.goto("/dashboard");
  const panel = page.getByRole("region", { name:"Colombo historical precipitation", exact:true });
  const button = panel.getByRole("button", { name:"Load historical report" });
  await button.click();
  await expect(panel.getByRole("status")).toHaveText("Incomplete observation window; total unavailable.");
  await expect(panel.locator(".historical-total")).toHaveText("Total: Unavailable");
  await expect(panel).toContainText("Coverage: 6/7");
  await expect(panel.locator("tbody tr").nth(2)).toHaveText("2020-01-03Unavailable");
  await button.click(); await expect(panel.getByRole("alert")).toContainText("could not be completed");
  await expect(panel.locator(".historical-result")).toHaveCount(0);
  await button.click(); await expect(panel.locator(".historical-total")).toHaveText("Total: 114.1 mm");
  expect(calls).toBe(3);
});

test("historical pending prevents duplicate clicks and API rejects caller selection", async ({ page, request }) => {
  let release!: () => void;
  const wait = new Promise<void>(resolve => { release = resolve; });
  let calls = 0;
  await page.route(`**${endpoint}`, async route => { calls++; await wait; await route.fulfill({ json:sample }); });
  await page.goto("/dashboard");
  const panel = page.getByRole("region", { name:"Colombo historical precipitation", exact:true });
  const button = panel.getByRole("button", { name:"Load historical report" });
  await button.click(); await expect(button).toBeDisabled(); await expect(panel).toHaveAttribute("aria-busy","true");
  expect(calls).toBe(1); release(); await expect(button).toBeEnabled();
  expect((await request.get(endpoint)).status()).toBe(405);
  expect((await request.post(endpoint+"?scenario=default")).status()).toBe(400);
  expect((await request.post(endpoint,{ data:" " })).status()).toBe(400);
});
