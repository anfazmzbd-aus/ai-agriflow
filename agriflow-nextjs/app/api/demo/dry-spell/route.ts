import { createDemoPost } from "../../../../lib/demo-request";
import { DemoFailure, runDemo } from "../../../../lib/python-demo-runner";

export const runtime = "nodejs";
export const POST = createDemoPost(
  scenario => runDemo(undefined, { scenario }),
  cause => cause instanceof DemoFailure ? cause.status : 502,
);
