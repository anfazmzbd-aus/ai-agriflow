import { createDemoPost } from "./demo-request.ts";

/** Historical selection belongs to the application; reject every query before execution. */
export function createHistoricalPost(run: () => Promise<unknown>, failure: (cause: unknown) => number) {
  const post = createDemoPost(run, failure);
  return async (request: Request): Promise<Response> => {
    if ([...new URL(request.url).searchParams].length) {
      return Response.json({ status: "error", code: "INVALID_REQUEST",
        message: "An empty POST without a query is required." },
        { status: 400, headers: { "cache-control": "no-store" } });
    }
    const response = await post(request);
    if (response.ok) return response;
    const messages: Record<number, string> = {
      400: "An empty POST without a query is required.",
      409: "A report or briefing is already running.",
      502: "The historical report could not be completed.",
      504: "The historical report timed out.",
    };
    const data = await response.json();
    return Response.json({ ...data, message: messages[response.status] },
      { status: response.status, headers: { "cache-control": "no-store" } });
  };
}
