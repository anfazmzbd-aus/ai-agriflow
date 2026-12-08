export type Scenario = "default" | "alternate";

const headers = { "cache-control": "no-store" };
const error = (status: number, code: string, message: string) =>
  Response.json({ status: "error", code, message }, { status, headers });

/** Shared route handler; injected execution makes rejection-before-launch observable. */
export function createDemoPost(
  run: (scenario: Scenario) => Promise<unknown>,
  failureStatus: (cause: unknown) => number,
): (request: Request) => Promise<Response> {
  return async request => {
    const params = [...new URL(request.url).searchParams.entries()];
    let scenario: Scenario = "default";
    if (params.length) {
      if (params.length !== 1 || params[0][0] !== "scenario" ||
          (params[0][1] !== "default" && params[0][1] !== "alternate")) {
        return error(400, "INVALID_REQUEST", "An empty POST with a valid scenario is required.");
      }
      scenario = params[0][1];
    }
    if (request.body) {
      const reader = request.body.getReader();
      try {
        // Reject on the first nonempty chunk without accumulating caller input.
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
    try { return Response.json(await run(scenario), { headers }); }
    catch (cause) {
      const status = failureStatus(cause);
      if (status === 409) return error(409, "DEMO_BUSY", "A fictional briefing is already running.");
      if (status === 504) return error(504, "DEMO_TIMEOUT", "The fictional briefing timed out.");
      return error(502, "DEMO_EXECUTION_FAILED", "The fictional briefing could not be completed.");
    }
  };
}
