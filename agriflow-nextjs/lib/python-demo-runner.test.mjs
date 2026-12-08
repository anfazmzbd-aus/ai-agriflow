import test from "node:test";
import assert from "node:assert/strict";
import { EventEmitter } from "node:events";
import { PassThrough } from "node:stream";
import { runDemo, validateOutput, MAX_STDOUT_BYTES } from "./python-demo-runner.ts";

const result = { schema_version: 1, status: "success", workflow: "agriflow.dry_spell",
  execution: "python", data_mode: "synthetic", briefing: "Fictional — text\nsecond line" };
const bytes = (v = result) => Buffer.from(JSON.stringify(v) + "\n");
function child() {
  const c = new EventEmitter();
  c.stdin = new PassThrough(); c.stdout = new PassThrough(); c.stderr = new PassThrough();
  c.kill = () => { setImmediate(() => c.emit("close", null, "SIGKILL")); return true; };
  return c;
}
function success(c, chunks, code = 0) {
  for (const b of chunks) c.stdout.write(b);
  c.stdout.end();
  c.stdout.once("end", () => c.emit("close", code, null));
}
test("multi-chunk UTF-8, fixed command and stripped extra fields", async () => {
  const c = child();
  const promise = runDemo("/checkout/agriflow-nextjs", { launch: (python, args, cwd) => {
    assert.deepEqual(args, ["-m", "apps.agriflow.browser_demo"]);
    assert.ok(python.endsWith(process.platform === "win32" ? "Scripts\\python.exe" : "bin/python"));
    assert.ok(cwd.endsWith("checkout")); return c;
  }});
  const b = bytes({ ...result, private: "discard" });
  success(c, [...b].map(x => Buffer.from([x])));
  assert.deepEqual(await promise, result);
});
test("exact raw byte limit and one over", () => {
  const overhead = bytes({ ...result, briefing: "" }).length;
  const exact = bytes({ ...result, briefing: "x".repeat(MAX_STDOUT_BYTES - overhead) });
  assert.equal(exact.length, MAX_STDOUT_BYTES);
  assert.equal(validateOutput(exact).briefing.length, MAX_STDOUT_BYTES - overhead);
  assert.throws(() => validateOutput(Buffer.concat([exact, Buffer.from(" ")])));
});
for (const [name, b] of [
  ["missing LF", bytes().subarray(0, -1)],
  ["invalid UTF-8", Buffer.from([255, 10])],
  ["invalid JSON", Buffer.from("{}{}\n")],
  ["array", Buffer.from("[]\n")],
  ["wrong schema", bytes({ ...result, schema_version: 2 })],
  ["wrong status", bytes({ ...result, status: "failed" })],
  ["wrong workflow", bytes({ ...result, workflow: "other" })],
  ["wrong execution", bytes({ ...result, execution: "fake" })],
  ["wrong mode", bytes({ ...result, data_mode: "live" })],
  ["wrong briefing", bytes({ ...result, briefing: null })],
]) test(name, () => assert.throws(() => validateOutput(b)));

test("nonzero after valid stdout", async () => {
  const c = child(); const p = runDemo(undefined, { launch: () => c });
  success(c, [bytes()], 1); await assert.rejects(p, { status: 502 });
});
test("spawn error then close settles safely", async () => {
  const c = child(); const p = runDemo(undefined, { launch: () => c });
  c.emit("error", new Error("private path")); c.emit("close", -2, null);
  await assert.rejects(p, { status: 502 });
});
test("synchronous spawn failure releases admission", async () => {
  await assert.rejects(runDemo(undefined, { launch: () => { throw Error("private"); } }), { status: 502 });
});
test("timeout kills and waits for close; overlap rejected; subsequent success", async () => {
  const c = child(); let killed;
  c.kill = () => { killed = true; setTimeout(() => c.emit("close", null, "SIGKILL"), 10); return true; };
  const p = runDemo(undefined, { launch: () => c, timeoutMs: 10 });
  await assert.rejects(runDemo(), { status: 409 });
  await assert.rejects(p, { status: 504 }); assert.equal(killed, true);
  const next = child(); const again = runDemo(undefined, { launch: () => next });
  success(next, [bytes()]); assert.deepEqual(await again, result);
});
test("overflow across chunks terminates", async () => {
  const c = child(); const p = runDemo(undefined, { launch: () => c });
  c.stdout.write(Buffer.alloc(MAX_STDOUT_BYTES)); c.stdout.write(Buffer.from("x"));
  await assert.rejects(p, { status: 502 });
});
test("signal and incomplete stdout rejected", async () => {
  for (const signal of [null, "SIGTERM"]) {
    const c = child(); const p = runDemo(undefined, { launch: () => c });
    c.stdout.write(bytes()); c.emit("close", 0, signal);
    await assert.rejects(p, { status: 502 });
  }
});


// Exercise the same handler exported by the Next.js route, without spawning Python.
const { createDemoPost } = await import("./demo-request.ts");
for (const [query, expected] of [["", "default"], ["?scenario=default", "default"], ["?scenario=alternate", "alternate"]]) {
  test(`route mapping ${query || "omitted"}`, async () => {
    const calls = [];
    const post = createDemoPost(async scenario => { calls.push(scenario); return result; }, () => 502);
    const response = await post(new Request(`http://localhost/api/demo/dry-spell${query}`, { method: "POST" }));
    assert.equal(response.status, 200);
    assert.equal(response.headers.get("cache-control"), "no-store");
    assert.deepEqual(await response.json(), result);
    assert.deepEqual(calls, [expected]);
  });
}
for (const query of ["?scenario", "?scenario=", "?scenario=unknown", "?scenario=DEFAULT", "?scenario=default&scenario=alternate", "?scenario=alternate&scenario=alternate", "?extra=x", "?scenario=alternate&extra=x", "?scenario=%20", "?scenario=--help"]) {
  test(`route rejects ${query} before launch`, async () => {
    let launches = 0;
    const post = createDemoPost(async () => { launches++; return result; }, () => 502);
    const response = await post(new Request(`http://localhost/api/demo/dry-spell${query}`, { method: "POST" }));
    assert.equal(response.status, 400);
    assert.equal((await response.json()).code, "INVALID_REQUEST");
    assert.equal(launches, 0);
  });
}
for (const body of [" ", "\t\r\n", "{}", '{"scenario":"alternate"}', "x".repeat(1_000_000)]) {
  test(`route rejects nonempty body of ${body.length} bytes before launch`, async () => {
    let launches = 0;
    const post = createDemoPost(async () => { launches++; return result; }, () => 502);
    const response = await post(new Request("http://localhost/api/demo/dry-spell?scenario=alternate", { method: "POST", body }));
    assert.equal(response.status, 400);
    assert.equal(launches, 0);
  });
}
test("stream cancellation on first nonempty chunk and stream errors reject before launch", async () => {
  let cancelled = false, launches = 0;
  const stream = new ReadableStream({
    start(controller) { controller.enqueue(new Uint8Array()); controller.enqueue(new Uint8Array([32])); },
    cancel() { cancelled = true; },
  });
  const post = createDemoPost(async () => { launches++; return result; }, () => 502);
  const response = await post(new Request("http://localhost/api/demo/dry-spell", { method: "POST", body: stream, duplex: "half" }));
  assert.equal(response.status, 400); assert.equal(cancelled, true); assert.equal(launches, 0);
  const failed = new ReadableStream({ start(controller) { controller.error(Error("private")); } });
  assert.equal((await post(new Request("http://localhost/api/demo/dry-spell", { method: "POST", body: failed, duplex: "half" }))).status, 400);
  assert.equal(launches, 0);
});
test("empty stream is accepted", async () => {
  let calls = 0;
  const post = createDemoPost(async () => { calls++; return result; }, () => 502);
  const body = new ReadableStream({ start(controller) { controller.close(); } });
  assert.equal((await post(new Request("http://localhost/api/demo/dry-spell", { method: "POST", body, duplex: "half" }))).status, 200);
  assert.equal(calls, 1);
});
for (const [status, code] of [[409, "DEMO_BUSY"], [504, "DEMO_TIMEOUT"], [502, "DEMO_EXECUTION_FAILED"]]) {
  test(`route retains safe ${status} response`, async () => {
    const post = createDemoPost(async () => { throw Error("private detail"); }, () => status);
    const response = await post(new Request("http://localhost/api/demo/dry-spell", { method: "POST" }));
    assert.equal(response.status, status);
    assert.equal((await response.json()).code, code);
  });
}
for (const scenario of ["default", "alternate"]) {
  test(`runner fixed ${scenario} argument mapping`, async () => {
    const c = child();
    const promise = runDemo("/checkout/agriflow-nextjs", { scenario, launch: (python, args) => {
      assert.deepEqual(args, scenario === "alternate"
        ? ["-m", "apps.agriflow.browser_demo", "--scenario", "alternate"]
        : ["-m", "apps.agriflow.browser_demo"]);
      return c;
    }});
    success(c, [bytes()]); assert.deepEqual(await promise, result);
  });
}
test("runner rejects invalid runtime selection before launch", async () => {
  let launches = 0;
  await assert.rejects(runDemo(undefined, { scenario: "unknown", launch: () => { launches++; return child(); } }), { status: 502 });
  assert.equal(launches, 0);
});
