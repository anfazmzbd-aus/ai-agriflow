import { createHistoricalPost } from "../../../../lib/historical-request";
import { DemoFailure, runHistorical } from "../../../../lib/python-demo-runner";

export const runtime = "nodejs";
export const POST = createHistoricalPost(
  () => runHistorical(), cause => cause instanceof DemoFailure ? cause.status : 502,
);
