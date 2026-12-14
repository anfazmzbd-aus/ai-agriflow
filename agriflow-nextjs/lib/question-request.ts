import { isValidQuestion } from "./question-contract.ts";

export const MAX_REQUEST_BYTES = 2048;
const headers = { "cache-control": "no-store" };
const invalid = () => Response.json({ status:"error", code:"INVALID_REQUEST",
  message:"Use JSON with one question of at most 512 UTF-8 bytes." }, { status:400, headers });

/** JSON.parse validates grammar; a single string property cannot contain an unquoted comma. */
export function decodeQuestionRequest(raw: Uint8Array): string {
  if (raw.byteLength > MAX_REQUEST_BYTES) throw new Error("oversized request");
  const text = new TextDecoder("utf-8", { fatal:true, ignoreBOM:true }).decode(raw);
  const value: unknown = JSON.parse(text);
  if (!value || typeof value !== "object" || Array.isArray(value) ||
      Object.keys(value).length !== 1 || !("question" in value) || !isValidQuestion(value.question)) {
    throw new Error("invalid request shape");
  }
  let quoted = false, escaped = false;
  for (const char of text) {
    if (quoted && escaped) { escaped = false; continue; }
    if (quoted && char.charCodeAt(0) === 92) { escaped = true; continue; }
    if (char.charCodeAt(0) === 34) quoted = !quoted;
    else if (!quoted && char === ",") throw new Error("duplicate or extra property");
  }
  return value.question;
}

export function createQuestionPost(run: (question: string) => Promise<unknown>, failure: (cause: unknown) => number) {
  return async (request: Request): Promise<Response> => {
    if ([...new URL(request.url).searchParams].length ||
        !/^application\/json(?:\s*;\s*charset=utf-8)?$/i.test(request.headers.get("content-type")?.trim() ?? "")) return invalid();
    let question: string;
    const chunks: Uint8Array[] = [];
    let size = 0;
    const reader = request.body?.getReader();
    try {
      if (!reader) return invalid();
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        size += value.byteLength;
        if (size > MAX_REQUEST_BYTES) { void reader.cancel().catch(() => {}); return invalid(); }
        chunks.push(value);
      }
      const raw = new Uint8Array(size);
      let offset = 0;
      for (const chunk of chunks) { raw.set(chunk, offset); offset += chunk.byteLength; }
      question = decodeQuestionRequest(raw);
    } catch { return invalid(); }
    finally { reader?.releaseLock(); }
    try { return Response.json(await run(question), { headers }); }
    catch (cause) {
      const code = failure(cause);
      const status = code === 409 || code === 504 ? code : 502;
      return Response.json({ status:"error", code: status === 409 ? "WORKFLOW_BUSY" : status === 504 ? "WORKFLOW_TIMEOUT" : "WORKFLOW_EXECUTION_FAILED",
        message: status === 409 ? "A workflow is already running. Try again." : status === 504 ? "The question timed out. Please try again." : "The question could not be completed. Please try again." }, { status, headers });
    }
  };
}
