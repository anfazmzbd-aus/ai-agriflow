import { isQuestionResult, isValidQuestion, type QuestionResult } from "./question-contract.ts";
import { isHistoricalResult, type HistoricalResult } from "./historical-result.ts";
import { spawn, type ChildProcessWithoutNullStreams } from "node:child_process";
import { resolve, join } from "node:path";
import { TextDecoder } from "node:util";
import type { Scenario } from "./demo-request";

export const MAX_STDOUT_BYTES = 16_384;
export type DemoResult = {
  schema_version: 1;
  status: "success";
  workflow: "agriflow.dry_spell";
  execution: "python";
  data_mode: "synthetic";
  briefing: string;
};
export class DemoFailure extends Error {
  readonly status: 409 | 502 | 504;
  constructor(status: 409 | 502 | 504) {
    super("AgriFlow demo unavailable");
    this.status = status;
  }
}

export function validateOutput(bytes: Buffer): DemoResult {
  if (bytes.length > MAX_STDOUT_BYTES || bytes.at(-1) !== 10) throw new DemoFailure(502);
  let value: unknown;
  try {
    value = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
  } catch {
    throw new DemoFailure(502);
  }
  if (!value || typeof value !== "object" || Array.isArray(value)) throw new DemoFailure(502);
  const v = value as Record<string, unknown>;
  if (v.schema_version !== 1 || v.status !== "success" ||
      v.workflow !== "agriflow.dry_spell" || v.execution !== "python" ||
      v.data_mode !== "synthetic" || typeof v.briefing !== "string") {
    throw new DemoFailure(502);
  }
  return { schema_version: 1, status: "success", workflow: "agriflow.dry_spell",
    execution: "python", data_mode: "synthetic", briefing: v.briefing };
}

type Launch = (python: string, args: string[], cwd: string) => ChildProcessWithoutNullStreams;
const launch: Launch = (python, args, cwd) => spawn(python, args, {
  cwd, shell: false, stdio: ["pipe", "pipe", "pipe"], windowsHide: true,
});
// Next may bundle routes separately; admission belongs to the Node process.
const processState = globalThis as typeof globalThis & { agriflowChildAdmission?: { active: boolean } };
const admission = processState.agriflowChildAdmission ??= { active: false };

/** Single coordinator per Node process; retain admission until the child closes. */
export async function runDemo(
  frontendRoot = process.cwd(),
  options: { launch?: Launch; timeoutMs?: number; scenario?: Scenario } = {},
): Promise<DemoResult> {
  const scenario = options.scenario ?? "default";
  if (scenario !== "default" && scenario !== "alternate") throw new DemoFailure(502);
  const args = scenario === "alternate"
    ? ["-m", "apps.agriflow.browser_demo", "--scenario", "alternate"]
    : ["-m", "apps.agriflow.browser_demo"];
  return runPython(frontendRoot, options, args, validateOutput);
}

async function runPython<T>(
  frontendRoot: string,
  options: { launch?: Launch; timeoutMs?: number; input?: Buffer },
  args: string[],
  validate: (bytes: Buffer) => T,
): Promise<T> {
  if (admission.active) throw new DemoFailure(409);
  admission.active = true;
  try {
    const root = resolve(frontendRoot, "..");
    const python = join(root, ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
    return await new Promise<T>((accept, reject) => {
      let child: ChildProcessWithoutNullStreams;
      try { child = (options.launch ?? launch)(python, args, root); }
      catch { reject(new DemoFailure(502)); return; }
      let failure: DemoFailure | undefined;
      let size = 0;
      const chunks: Buffer[] = [];
      let ended = false;
      let settled = false;
      const fail = (status: 502 | 504) => {
        failure ??= new DemoFailure(status);
        chunks.length = 0;
        child.kill("SIGKILL");
      };
      const timer = setTimeout(() => fail(504), options.timeoutMs ?? 15_000);
      child.stdin.end(options.input);
      child.stdin.on("error", () => fail(502));
      child.stdout.on("data", (chunk: Buffer) => {
        if (failure) return;
        size += chunk.length;
        if (size > MAX_STDOUT_BYTES) { fail(502); return; }
        chunks.push(chunk);
      });
      child.stdout.on("end", () => { ended = true; });
      child.stdout.on("error", () => fail(502));
      child.stderr.resume();
      child.stderr.on("error", () => fail(502));
      child.on("error", () => { failure ??= new DemoFailure(502); });
      child.on("close", (code, signal) => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        if (failure || code !== 0 || signal || !ended) {
          reject(failure ?? new DemoFailure(502)); return;
        }
        try { accept(validate(Buffer.concat(chunks, size))); }
        catch { reject(new DemoFailure(502)); }
      });
    });
  } finally { admission.active = false; }
}

export function validateHistoricalOutput(bytes: Buffer): HistoricalResult {
  if (bytes.length > MAX_STDOUT_BYTES || bytes.at(-1) !== 10) throw new DemoFailure(502);
  try {
    const value: unknown = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
    if (!isHistoricalResult(value)) throw new DemoFailure(502);
    return value;
  } catch { throw new DemoFailure(502); }
}

/** Fixed application-owned command; shares admission and cleanup with the synthetic runner. */
export function runHistorical(
  frontendRoot = process.cwd(),
  options: { launch?: Launch; timeoutMs?: number } = {},
): Promise<HistoricalResult> {
  return runPython(frontendRoot, options,
    ["-m", "apps.agriflow.historical_demo", "--workflow", "agriflow.historical_rainfall"],
    validateHistoricalOutput);
}

export function validateQuestionOutput(bytes: Buffer): QuestionResult {
  if (bytes.length > MAX_STDOUT_BYTES || bytes.at(-1) !== 10) throw new DemoFailure(502);
  try {
    const value: unknown = JSON.parse(new TextDecoder("utf-8", { fatal:true }).decode(bytes));
    if (!isQuestionResult(value)) throw new DemoFailure(502);
    return value;
  } catch { throw new DemoFailure(502); }
}

/** Caller text is bounded stdin data, never part of the application-owned argv. */
export function runQuestion(question: string, frontendRoot = process.cwd(),
  options: { launch?: Launch; timeoutMs?: number } = {}): Promise<QuestionResult> {
  if (!isValidQuestion(question)) return Promise.reject(new DemoFailure(502));
  const input = Buffer.from(JSON.stringify({ question }) + "\n", "utf-8");
  if (input.length > 2048) return Promise.reject(new DemoFailure(502));
  return runPython(frontendRoot, { ...options, input }, ["-m", "apps.agriflow.question_demo"], validateQuestionOutput);
}
