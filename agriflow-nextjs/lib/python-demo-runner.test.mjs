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

// Historical boundary shares the existing runner coordinator.
import { runHistorical, validateHistoricalOutput } from "./python-demo-runner.ts";
import { createHistoricalPost } from "./historical-request.ts";
const historical = {"schema_version": 1, "status": "success", "workflow": "agriflow.historical_rainfall", "execution": "langgraph", "data_mode": "historical", "report": {"station": "CEM00043466", "station_name": "COLOMBO", "units": "mm", "start_date": "2020-01-01", "end_date": "2020-01-07", "coverage": 7, "expected_days": 7, "total_tenths_mm": 1141, "total_mm": 114.1, "days": [{"date": "2020-01-01", "tenths_mm": 0, "mm": 0.0}, {"date": "2020-01-02", "tenths_mm": 0, "mm": 0.0}, {"date": "2020-01-03", "tenths_mm": 1123, "mm": 112.3}, {"date": "2020-01-04", "tenths_mm": 0, "mm": 0.0}, {"date": "2020-01-05", "tenths_mm": 18, "mm": 1.8}, {"date": "2020-01-06", "tenths_mm": 0, "mm": 0.0}, {"date": "2020-01-07", "tenths_mm": 0, "mm": 0.0}], "issues": [], "citation": "Menne et al. (2012), GHCN-Daily Version 3. https://doi.org/10.7289/V5D21VHZ", "caveats": ["Historical NOAA record dates; not a forecast.", "GSOD/GTS reports may differ from true daily observations.", "Observation time was not supplied. Soil moisture is unavailable."], "measurement_flag": "", "quality_flag": "", "source_flag": "S", "observation_time": null, "soil_moisture": null, "source_url": "https://noaa-ghcn-pds.s3.amazonaws.com/csv/by_station/CEM00043466.csv", "terms_url": "https://registry.opendata.aws/noaa-ghcn/", "license": "CC0-1.0"}};
const historicalBytes = value => Buffer.from(JSON.stringify(value ?? historical) + "\n");
test("historical fixed invocation and bidirectional shared admission", async () => {
  const c = child();
  const p = runHistorical("/checkout/agriflow-nextjs", { launch: (python, args) => {
    assert.deepEqual(args, ["-m", "apps.agriflow.historical_demo", "--workflow", "agriflow.historical_rainfall"]);
    return c;
  }});
  await assert.rejects(runDemo(), { status: 409 });
  success(c, [historicalBytes()]); assert.deepEqual(await p, historical);
  const d = child(); const q = runDemo(undefined, { launch: () => d });
  await assert.rejects(runHistorical(), { status: 409 });
  success(d, [bytes()]); await q;
});
test("historical timeout, close and recovery", async () => {
  const c = child(); const p = runHistorical(undefined, { launch: () => c, timeoutMs: 1 });
  await assert.rejects(p, { status: 504 });
  const d = child(); const q = runHistorical(undefined, { launch: () => d });
  success(d, [historicalBytes()]); assert.equal((await q).report.total_mm, 114.1);
});
test("historical incomplete remains a document with null total", () => {
  const value = structuredClone(historical);
  value.status = "incomplete"; value.report.coverage = 6;
  value.report.days[2].mm = null; value.report.days[2].tenths_mm = null;
  value.report.total_mm = null; value.report.total_tenths_mm = null;
  value.report.issues = ["2020-01-03: missing observation"];
  assert.deepEqual(validateHistoricalOutput(historicalBytes(value)), value);
});
for (const [name, change] of [
  ["schema", v => v.schema_version = 2], ["engine", v => v.execution = "native"],
  ["mode", v => v.data_mode = "synthetic"], ["workflow", v => v.workflow = "unknown"],
  ["station", v => v.report.station = "wrong"], ["total", v => v.report.total_mm = 0],
  ["integer total", v => v.report.total_tenths_mm = 1140],
  ["coverage", v => v.report.coverage = 6], ["date", v => v.report.days[0].date = "2020-02-01"],
  ["row", v => v.report.days[2].mm = 112.4], ["rows", v => v.report.days.pop()],
  ["units", v => v.report.units = "inches"], ["flags", v => v.report.quality_flag = "X"],
  ["missing row", v => v.report.days[2].mm = null],
  ["no issues", v => v.status = "incomplete"], ["citation", v => v.report.citation = ""],
  ["source", v => v.report.source_url = "https://example.com"],
  ["soil", v => v.report.soil_moisture = 18], ["time", v => v.report.observation_time = "0800"],
]) test(`historical rejects ${name}`, () => {
  const value = structuredClone(historical); change(value);
  assert.throws(() => validateHistoricalOutput(historicalBytes(value)), { status: 502 });
});
for (const invalid of [Buffer.from([255, 10]), Buffer.from("[]\n"), Buffer.from("{}"), Buffer.alloc(16385)]) {
  test(`historical invalid bytes ${invalid.length}`, () =>
    assert.throws(() => validateHistoricalOutput(invalid), { status: 502 }));
}
test("historical request rejection precedes launch", async () => {
  let calls = 0;
  const post = createHistoricalPost(async () => { calls++; return historical; }, () => 502);
  for (const [query, body] of [["?scenario=default", undefined], ["?workflow=agriflow.historical_rainfall", undefined],
    ["", " "], ["", "{}"], ["?x=1&x=2", undefined]]) {
    assert.equal((await post(new Request(`http://localhost/api/reports/colombo${query}`, { method: "POST", body }))).status, 400);
  }
  assert.equal(calls, 0);
  const response = await post(new Request("http://localhost/api/reports/colombo", { method: "POST" }));
  assert.equal(response.status, 200); assert.equal(response.headers.get("cache-control"), "no-store");
  assert.equal(calls, 1);
});
for (const code of [409, 502, 504]) test(`historical safe failure ${code}`, async () => {
  const post = createHistoricalPost(async () => { throw Error("private"); }, () => code);
  const response = await post(new Request("http://localhost/api/reports/colombo", { method: "POST" }));
  assert.equal(response.status, code); assert.ok(!(await response.text()).includes("private"));
});


import { runQuestion, validateQuestionOutput } from "./python-demo-runner.ts";
import { createQuestionPost, decodeQuestionRequest } from "./question-request.ts";
import { isQuestionResult, isValidQuestion } from "./question-contract.ts";
const planned = { schema_version:1, decision:{ outcome:"execute", workflow_id:"agriflow.historical_rainfall", reason:"Supported historical window." }, result:historical };
const qbytes = value => Buffer.from(JSON.stringify(value ?? planned)+"\n");
const jsonRequest = (body, query="", headers={ "content-type":"application/json" }) =>
  new Request("http://localhost/api/questions"+query,{ method:"POST", headers, body });

test("question is stdin data with fixed argv and shared admission in both directions", async () => {
  const question = 'Run the default fictional briefing; "quoted" & --workflow evil 雨';
  const c = child(); let stdin="";
  c.stdin.on("data", chunk => { stdin += chunk.toString("utf8"); });
  const p = runQuestion(question,"/checkout/agriflow-nextjs",{ launch:(python,args,cwd) => {
    assert.deepEqual(args,["-m","apps.agriflow.question_demo"]); assert.ok(!args.includes(question)); return c;
  }});
  await assert.rejects(runDemo(),{ status:409 }); await assert.rejects(runHistorical(),{ status:409 });
  success(c,[qbytes()]); await p;
  assert.equal(stdin,JSON.stringify({ question })+"\n");
  const d = child(); const q = runHistorical(undefined,{ launch:() => d });
  await assert.rejects(runQuestion("hello"),{ status:409 }); success(d,[historicalBytes()]); await q;
});
test("question rejects invalid data before launch, timeout and recovery", async () => {
  let calls=0;
  for(const value of ["x".repeat(513),"雨".repeat(171),"\u0000","\ud800",null]) {
    await assert.rejects(runQuestion(value,undefined,{ launch:() => { calls++; return child(); } }),{ status:502 });
  }
  assert.equal(calls,0);
  const c=child(); const p=runQuestion("hello",undefined,{ launch:() => c,timeoutMs:1 });
  await assert.rejects(p,{ status:504 });
  const d=child(); const q=runQuestion("hello",undefined,{ launch:() => d });
  success(d,[qbytes()]); assert.deepEqual(await q,planned);
});
test("question result invariants reject execution on clarification/unknown IDs", () => {
  for (const outcome of ["clarify","unsupported"]) {
    const value={ schema_version:1,decision:{ outcome,workflow_id:null,reason:"No domain workflow." },result:null };
    assert.deepEqual(validateQuestionOutput(qbytes(value)),value);
    assert.equal(isQuestionResult({...value,result:{ briefing:"wrong" }}),false);
    assert.equal(isQuestionResult({...value,decision:{...value.decision,workflow_id:"agriflow.dry_spell"}}),false);
  }
  for (const workflow_id of ["agriflow.dry_spell","agriflow.dry_spell.alternate"]) {
    assert.ok(isQuestionResult({ ...planned,decision:{...planned.decision,workflow_id},result:{ briefing:"Fictional result" } }));
  }
  for(const change of [v=>v.schema_version=2,v=>v.decision.outcome="unknown",v=>v.decision.workflow_id="evil",
    v=>v.decision.reason="",v=>v.decision.reason="x".repeat(513),v=>v.result=null,
    v=>v.result.report.total_mm=1,v=>v.decision.workflow_id="agriflow.dry_spell"]) {
    const value=structuredClone(planned);change(value);assert.throws(()=>validateQuestionOutput(qbytes(value)),{status:502});
  }
  for(const value of [Buffer.from([255,10]),Buffer.from("{}"),Buffer.from("[]\n"),Buffer.alloc(16385)]) {
    assert.throws(()=>validateQuestionOutput(value),{status:502});
  }
});
test("strict request shape, streaming byte cap, Unicode and zero calls on invalid input", async () => {
  let calls=0;
  const post=createQuestionPost(async question=>{ calls++; return {question}; },()=>502);
  for(const raw of ['{}','[]','{"question":1}','{"question":"x","extra":1}',
    '{"question":"x","question":"y"}','{"question":"x","ques\\u0074ion":"y"}',
    '{"question":"\\ud800"}','{"question":"\\u0000"}','\u00a0{"question":"x"}',
    JSON.stringify({question:"x".repeat(513)}),JSON.stringify({question:"雨".repeat(171)}),"x".repeat(2049),Buffer.from([255])]) {
    assert.equal((await post(jsonRequest(raw))).status,400);
  }
  assert.equal((await post(jsonRequest('{"question":"x"}',"?workflow=x"))).status,400);
  assert.equal((await post(jsonRequest('{"question":"x"}',"",{}))).status,400);
  assert.equal((await post(jsonRequest('{"question":"x"}',"",{"content-type":"text/plain"}))).status,400);
  assert.equal(calls,0);
  for(const question of [""," \n\t","x".repeat(512),"雨".repeat(170)]) {
    assert.equal((await post(jsonRequest(JSON.stringify({question})))).status,200);
  }
  assert.equal(calls,4);
  assert.equal(decodeQuestionRequest(Buffer.from('{"ques\\u0074ion":""}')) , "");
  assert.equal(isValidQuestion("\u0085"),false);
  let cancelled=false;
  const stream=new ReadableStream({ start(controller){ controller.enqueue(new Uint8Array(2049)); },cancel(){cancelled=true;} });
  const request=new Request("http://localhost/api/questions",{method:"POST",headers:{"content-type":"application/json","content-length":"1"},body:stream,duplex:"half"});
  assert.equal((await post(request)).status,400);assert.equal(cancelled,true);assert.equal(calls,4);
});
test("question chunked empty-body/read failure and safe execution errors", async () => {
  const post=createQuestionPost(async()=>planned,cause=>cause.status);
  for (const stream of [new ReadableStream({ start(c){c.close();} }),new ReadableStream({ start(c){c.error(Error("private"));} })]) {
    const request=new Request("http://localhost/api/questions",{method:"POST",headers:{"content-type":"application/json"},body:stream,duplex:"half"});
    assert.equal((await post(request)).status,400);
  }
  const stream=new ReadableStream({start(c){for(const b of Buffer.from('{"question":""}'))c.enqueue(Uint8Array.of(b));c.close();}});
  const response=await post(new Request("http://localhost/api/questions",{method:"POST",headers:{"content-type":"application/json"},body:stream,duplex:"half"}));
  assert.equal(response.status,200);assert.equal(response.headers.get("cache-control"),"no-store");
  for(const code of [409,502,504,500]) {
    const fail=createQuestionPost(async()=>{throw {status:code,private:"secret"};},cause=>cause.status);
    const response=await fail(jsonRequest('{"question":""}'));
    assert.equal(response.status,code===500?502:code);assert.ok(!(await response.text()).includes("secret"));
  }
});


test("question JSON quoting and incomplete historical envelope remain faithful", () => {
  const tricky = "Comma, \"quoted\" and \\ path 雨";
  assert.equal(decodeQuestionRequest(Buffer.from(JSON.stringify({question:tricky}))),tricky);
  assert.throws(() => decodeQuestionRequest(Buffer.concat([Buffer.from([239,187,191]),Buffer.from('{"question":""}')])));
  const incomplete=structuredClone(historical);
  incomplete.status="incomplete"; incomplete.report.coverage=6;
  incomplete.report.days[2].mm=null; incomplete.report.days[2].tenths_mm=null;
  incomplete.report.total_mm=null; incomplete.report.total_tenths_mm=null;
  incomplete.report.issues=["2020-01-03: missing observation"];
  assert.ok(isQuestionResult({...planned,result:incomplete}));
});
