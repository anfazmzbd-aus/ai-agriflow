import { test, expect, type Request } from "@playwright/test";
import matrix from "../../tests/fixtures/workflow_questions.json";

const endpoint = "/api/questions";
for (const [index, item] of matrix.entries()) {
  test(`real question matrix ${index + 1}: ${item.outcome}`, async ({ page }, info) => {
    await page.setViewportSize({ width:390, height:844 });
    await page.route("**/*", route => new URL(route.request().url()).hostname === "127.0.0.1" ? route.continue() : route.abort());
    const requests: Request[] = [];
    page.on("request", request => { if (new URL(request.url()).pathname === endpoint) requests.push(request); });
    await page.goto("/dashboard", { waitUntil:"networkidle" });
    const panel = page.getByRole("region", { name:"Ask AgriFlow", exact:true });
    const question = panel.getByRole("textbox", { name:"Your question", exact:true });
    await question.fill(item.question);
    expect(requests).toHaveLength(0);
    const waiting = page.waitForResponse(response => new URL(response.url()).pathname === endpoint);
    await panel.getByRole("button", { name:"Submit question", exact:true }).click();
    const response = await waiting;
    expect(response.status()).toBe(200);
    const data = await response.json();
    expect(data.decision.outcome).toBe(item.outcome);
    expect(data.decision.workflow_id).toBe(item.workflow_id);
    expect(data.decision.reason.length).toBeGreaterThan(0);
    await expect(panel.getByRole("status")).toHaveText("Question processed.");
    await expect(panel.locator(".question-reason")).toHaveText(data.decision.reason);
    await expect(panel.locator(".question-decision")).toHaveText(item.outcome === "execute" ? "Decision: Execute workflow" : item.outcome === "clarify" ? "Decision: Clarification needed" : "Decision: Unsupported request");
    if (item.workflow_id === "agriflow.historical_rainfall") {
      expect(data.result.execution).toBe("langgraph"); expect(data.result.report.coverage).toBe(7);
      expect(data.result.report.total_mm).toBe(114.1);
      await expect(panel.locator(".historical-total")).toHaveText("Total: 114.1 mm");
      const daily = ["0.0","0.0","112.3","0.0","1.8","0.0","0.0"];
      for (const [i, value] of daily.entries()) await expect(panel.locator("tbody tr").nth(i)).toHaveText(`2020-01-0${i+1}${value}`);
      await expect(panel).toContainText("Coverage: 7/7"); await expect(panel).toContainText(data.result.report.citation);
      await expect(panel).toContainText("GSOD"); await expect(panel).toContainText("Observation time was not supplied");
    } else if (item.workflow_id) {
      expect(await panel.locator(".dry-spell-result").textContent()).toBe(data.result.briefing);
      expect(data.result.briefing).toContain(item.workflow_id.endsWith("alternate") ? "42.0%" : "18.0%");
      expect(data.result.briefing).toContain(item.workflow_id.endsWith("alternate") ? "12.5 mm" : "5.0 mm");
    } else {
      expect(data.result).toBeNull();
      await expect(panel.locator(".historical-result,.dry-spell-result")).toHaveCount(0);
      if(index === 5) await expect(panel).toContainText("2020-01-01 through 2020-01-07");
    }
    expect(requests).toHaveLength(1); expect(requests[0].method()).toBe("POST");
    expect(new URL(requests[0].url()).search).toBe(""); expect(requests[0].postDataJSON()).toEqual({ question:item.question });
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    expect(await panel.evaluate(e => e.scrollWidth <= e.clientWidth)).toBe(true);
    await info.attach("question-result-time", { body:JSON.stringify({ utc:new Date().toISOString(), index, outcome:item.outcome }), contentType:"application/json" });
    if(index === 0) await panel.screenshot({ path:info.outputPath("question-historical-390.png") });
  });
}

test("pending submission is single-flight and new submission clears stale output before recovery", async ({ page }) => {
  let release!: () => void;
  const wait = new Promise<void>(resolve => { release = resolve; });
  let calls = 0;
  const decision = { schema_version:1, decision:{ outcome:"unsupported",workflow_id:null,reason:"No forecast is available." },result:null };
  await page.route(`**${endpoint}`, async route => {
    calls++;
    if (calls === 1) { await wait; return route.fulfill({ json:decision }); }
    if (calls === 2) return route.fulfill({ status:502, json:{ private:"secret" } });
    return route.fulfill({ json:decision });
  });
  await page.goto("/dashboard");
  const panel = page.getByRole("region", { name:"Ask AgriFlow", exact:true });
  const field = panel.getByRole("textbox", { name:"Your question" });
  const button = panel.getByRole("button", { name:"Submit question" });
  await field.fill("tomorrow?"); await button.click();
  await expect(button).toBeDisabled(); await expect(field).toBeDisabled();
  await expect(panel).toHaveAttribute("aria-busy","true"); expect(calls).toBe(1);
  release(); await expect(panel.locator(".question-reason")).toHaveText(decision.decision.reason);
  await field.fill("new question"); await expect(panel.locator(".question-answer")).toHaveCount(0);
  await button.click(); await expect(panel.getByRole("alert")).toContainText("could not be completed");
  await expect(panel.locator(".question-answer")).toHaveCount(0);
  await button.click(); await expect(panel.getByRole("status")).toHaveText("Question processed."); expect(calls).toBe(3);
});

test("invalid input and malformed success never display a workflow result", async ({ page, request }) => {
  await page.goto("/dashboard");
  const panel = page.getByRole("region", { name:"Ask AgriFlow", exact:true });
  let calls=0;
  await page.route(`**${endpoint}`, route => { calls++; return route.fulfill({json:{schema_version:1,decision:{outcome:"execute",workflow_id:"unknown",reason:"unsafe"},result:{briefing:"unsafe"}}}); });
  await panel.getByRole("textbox", {name:"Your question"}).fill("x".repeat(513));
  await panel.getByRole("button", {name:"Submit question"}).click();
  await expect(panel.getByRole("alert")).toContainText("512 UTF-8 bytes"); expect(calls).toBe(0);
  await panel.getByRole("textbox", {name:"Your question"}).fill("hello");
  await panel.getByRole("button", {name:"Submit question"}).click();
  await expect(panel.getByRole("alert")).toContainText("could not be completed");
  await expect(panel.locator(".question-answer")).toHaveCount(0); expect(calls).toBe(1);
  expect((await request.get(endpoint)).status()).toBe(405);
  expect((await request.post(endpoint+"?workflow=evil",{data:{question:""}})).status()).toBe(400);
  expect((await request.post(endpoint,{data:{question:"",extra:true}})).status()).toBe(400);
});
