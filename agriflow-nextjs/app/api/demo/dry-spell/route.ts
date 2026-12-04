import { DemoFailure, runDemo } from "../../../../lib/python-demo-runner";

export const runtime = "nodejs";
const headers = { "cache-control": "no-store" };
const error = (status: number, code: string, message: string) =>
  Response.json({ status: "error", code, message }, { status, headers });

export async function POST(request: Request): Promise<Response> {
  if (new URL(request.url).search) return error(400, "INVALID_REQUEST", "An empty POST is required.");
  if (request.body) {
    const reader = request.body.getReader();
    try {
      // Read at most the first nonempty chunk; never concatenate request input.
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        if (value.byteLength) {
          void reader.cancel().catch(() => {});
          return error(400, "INVALID_REQUEST", "An empty POST is required.");
        }
      }
    } catch { return error(400, "INVALID_REQUEST", "An empty POST is required."); }
    finally { reader.releaseLock(); }
  }
  try { return Response.json(await runDemo(), { headers }); }
  catch (cause) {
    const status = cause instanceof DemoFailure ? cause.status : 502;
    if (status === 409) return error(409, "DEMO_BUSY", "A fictional briefing is already running.");
    if (status === 504) return error(504, "DEMO_TIMEOUT", "The fictional briefing timed out.");
    return error(502, "DEMO_EXECUTION_FAILED", "The fictional briefing could not be completed.");
  }
}
