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
