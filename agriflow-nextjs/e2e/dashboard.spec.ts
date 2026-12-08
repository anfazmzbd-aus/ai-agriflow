import { test, expect, type Request } from "@playwright/test";

const endpoint = "/api/demo/dry-spell";
const briefing = [
  "AgriFlow DEMO — fictional Sri Lankan dry-spell briefing",
  "Site: Fictional dry-zone plot, Sri Lanka",
  "Rainfall (fictional, last 7 days): 5.0 mm",
  "Soil moisture (fictional): 18.0%",
  "Summary: Both inputs are synthetic; this briefing demonstrates workflow composition.",
  "This is a reference demonstration, not a forecast or farming recommendation.",
].join("\n");
const success = {
  schema_version: 1, status: "success", workflow: "agriflow.dry_spell",
  execution: "python", data_mode: "synthetic", briefing,
};
const generic = "The fictional briefing could not be completed. Please try again.";

const alternateBriefing = [
  "AgriFlow DEMO — fictional Sri Lankan dry-spell briefing",
  "Site: Fictional alternate plot, Sri Lanka",
  "Rainfall (fictional, last 3 days): 12.5 mm",
  "Soil moisture (fictional): 42.0%",
  "Summary: Both inputs are synthetic; this briefing demonstrates workflow composition.",
  "This is a reference demonstration, not a forecast or farming recommendation.",
].join("\n");
for (const { scenario, query, expected } of [
  { scenario: "default", query: "", expected: briefing },
  { scenario: "alternate", query: "?scenario=alternate", expected: alternateBriefing },
]) {
test(`real Python: ${scenario} one click sends one empty POST and renders exact briefing`, async ({
  page,
}, testInfo) => {
  const requests: Request[] = [];
  const observed = new Set<Request>();
  page.on("request", request => {
    if (new URL(request.url()).pathname === endpoint && !observed.has(request)) {
      observed.add(request);
      requests.push(request);
    }
  });
  try {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/dashboard", { waitUntil: "networkidle" });
    const region = page.getByRole("region", { name: "Dry-spell briefing demo", exact: true });
    const button = region.getByRole("button", { name: "Run fictional briefing", exact: true });
    await expect(region).toHaveAttribute("aria-busy", "false");
    const selector = region.getByRole("combobox", { name: "Fictional scenario", exact: true });
    await expect(selector).toHaveValue("default");
    await expect(selector.locator("option")).toHaveText(["Default fictional plot", "Alternate fictional plot"]);
    expect(requests).toHaveLength(0);
    if (scenario === "alternate") await selector.selectOption("alternate");
    await page.waitForLoadState("networkidle");
    expect(requests).toHaveLength(0);
    const responsePromise = page.waitForResponse(response =>
      new URL(response.url()).pathname === endpoint);
    await button.click();
    const response = await responsePromise;
    expect(response.status()).toBe(200);
    expect(await response.json()).toEqual({ ...success, briefing: expected });
    await expect(region.getByRole("status")).toHaveText("Fictional briefing complete.");
    await expect(region).toHaveAttribute("aria-busy", "false");
    await expect(button).toBeEnabled();
    await page.waitForLoadState("networkidle");
    expect(requests).toHaveLength(1);
    expect(requests[0].method()).toBe("POST");
    expect(new URL(requests[0].url()).search).toBe(query);
    expect(requests[0].postDataBuffer()?.length ?? 0).toBe(0);
    const output = region.locator(".dry-spell-result");
    expect(await output.textContent()).toBe(expected);
    expect(await output.textContent()).toBe((await response.json()).briefing);
    const dimensions = await output.evaluate(element => {
      const panel = element.closest("section")!;
      const bounds = panel.getBoundingClientRect();
      return {
        viewport: window.innerWidth,
        documentScroll: document.documentElement.scrollWidth,
        documentClient: document.documentElement.clientWidth,
        panelLeft: bounds.left, panelRight: bounds.right,
        resultScroll: element.scrollWidth, resultClient: element.clientWidth,
      };
    });
    await testInfo.attach("narrow-screen-dimensions", {
      body: JSON.stringify(dimensions), contentType: "application/json",
    });
    expect(dimensions.documentScroll, JSON.stringify(dimensions)).toBeLessThanOrEqual(dimensions.documentClient);
    expect(dimensions.panelLeft, JSON.stringify(dimensions)).toBeGreaterThanOrEqual(0);
    expect(dimensions.panelRight, JSON.stringify(dimensions)).toBeLessThanOrEqual(dimensions.viewport);
    expect(dimensions.resultScroll, JSON.stringify(dimensions)).toBeLessThanOrEqual(dimensions.resultClient);
    await page.screenshot({ path: testInfo.outputPath(`${scenario}-390.png`), fullPage: true });
    await testInfo.attach("scenario-success-time", {
      body: JSON.stringify({ scenario, utc: new Date().toISOString() }), contentType: "application/json",
    });
  } finally {
    await testInfo.attach("demo-requests", {
      body: JSON.stringify(requests.map((request, index) => ({
        observedId: index + 1, url: request.url(), method: request.method(),
        body: request.postData(),
      })), null, 2),
      contentType: "application/json",
    });
  }
});

}

test("controlled pending state holds admission UI until completion", async ({ page }) => {
  let release!: () => void;
  const held = new Promise<void>(resolve => { release = resolve; });
  let calls = 0;
  await page.route("**/api/demo/dry-spell", async route => {
    calls++;
    await held;
    await route.fulfill({ json: success });
  });
  await page.goto("/dashboard");
  const region = page.getByRole("region", { name: "Dry-spell briefing demo", exact: true });
  const button = region.getByRole("button", { name: "Run fictional briefing", exact: true });
  try {
    await button.click();
    await expect(region).toHaveAttribute("aria-busy", "true");
    await expect(region.getByRole("status")).toHaveText("Running the fictional briefing…");
    await expect(region.getByRole("button", { name: "Running briefing…", exact: true })).toBeDisabled();
    await expect(region.getByRole("combobox", { name: "Fictional scenario", exact: true })).toBeDisabled();
  } finally { release(); }
  await expect(region.getByRole("status")).toHaveText("Fictional briefing complete.");
  await expect(button).toBeEnabled();
  expect(calls).toBe(1);
});

const failures = [
  { name: "busy", status: 409, body: "{}", message: "A fictional briefing is already running. Try again when it finishes." },
  { name: "timeout", status: 504, body: "{}", message: "The fictional briefing timed out. You can try again." },
  { name: "generic backend failure", status: 502, body: '{"private":"never display"}', message: generic },
  { name: "malformed JSON", status: 200, body: "{", message: generic },
  ...[
    { schema_version: 2 }, { status: "failed" }, { workflow: "other" },
    { execution: "fake" }, { data_mode: "live" }, { briefing: 42 },
  ].map((field, index) => ({
    name: `invalid envelope field ${index + 1}`, status: 200,
    body: JSON.stringify({ ...success, ...field }), message: generic,
  })),
];
for (const failure of failures) {
  test(`controlled ${failure.name} restores user retry`, async ({ page }) => {
    await page.route("**/api/demo/dry-spell", route => route.fulfill({
      status: failure.status, contentType: "application/json", body: failure.body,
    }));
    await page.goto("/dashboard");
    const region = page.getByRole("region", { name: "Dry-spell briefing demo", exact: true });
    const button = region.getByRole("button", { name: "Run fictional briefing", exact: true });
    await button.click();
    await expect(region.getByRole("status")).toHaveText(failure.message);
    await expect(region).toHaveAttribute("aria-busy", "false");
    await expect(button).toBeEnabled();
    await expect(region.locator(".dry-spell-result")).toHaveCount(0);
  });
}

test("controlled failure clears stale output and explicit retry succeeds", async ({ page }) => {
  let calls = 0;
  let release!: () => void;
  const held = new Promise<void>(resolve => { release = resolve; });
  await page.route("**/api/demo/dry-spell", async route => {
    calls++;
    if (calls === 2) {
      await held;
      await route.fulfill({ status: 502, json: { status: "error" } });
    } else { await route.fulfill({ json: success }); }
  });
  await page.goto("/dashboard");
  const region = page.getByRole("region", { name: "Dry-spell briefing demo", exact: true });
  const button = region.getByRole("button", { name: "Run fictional briefing", exact: true });
  await button.click();
  await expect(region.getByRole("status")).toHaveText("Fictional briefing complete.");
  expect(await region.locator(".dry-spell-result").textContent()).toBe(briefing);
  try {
    await button.click();
    await expect(region).toHaveAttribute("aria-busy", "true");
    await expect(region.locator(".dry-spell-result")).toHaveCount(0);
  } finally { release(); }
  await expect(region.getByRole("status")).toHaveText(generic);
  expect(calls).toBe(2);
  await button.click();
  await expect(region.getByRole("status")).toHaveText("Fictional briefing complete.");
  expect(await region.locator(".dry-spell-result").textContent()).toBe(briefing);
  expect(calls).toBe(3);
});


test("selection clears stale output and sends no request until explicit activation", async ({ page }) => {
  let calls = 0;
  await page.route("**/api/demo/dry-spell*", route => {
    calls++;
    return route.fulfill({ json: success });
  });
  await page.goto("/dashboard", { waitUntil: "networkidle" });
  const region = page.getByRole("region", { name: "Dry-spell briefing demo", exact: true });
  const selector = region.getByRole("combobox", { name: "Fictional scenario", exact: true });
  expect(calls).toBe(0);
  await region.getByRole("button", { name: "Run fictional briefing", exact: true }).click();
  await expect(region.locator(".dry-spell-result")).toHaveText(briefing);
  expect(calls).toBe(1);
  await selector.selectOption("alternate");
  await expect(region.locator(".dry-spell-result")).toHaveCount(0);
  await expect(region.getByRole("status")).toHaveText("");
  await page.waitForLoadState("networkidle");
  expect(calls).toBe(1);
});

test("real route preserves GET 405 and rejects malformed POST requests", async ({ request }) => {
  expect((await request.get(endpoint)).status()).toBe(405);
  for (const query of ["?scenario=", "?scenario=unknown", "?scenario=default&scenario=alternate", "?extra=x"]) {
    expect((await request.post(endpoint + query)).status()).toBe(400);
  }
  for (const data of [" ", "\t\r\n", "{}", '{"scenario":"alternate"}']) {
    expect((await request.post(endpoint, { data })).status()).toBe(400);
  }
  const response = await request.post(endpoint + "?scenario=default");
  expect(response.status()).toBe(200);
  expect(await response.json()).toEqual(success);
});
