import { createQuestionPost } from "../../../lib/question-request";
import { DemoFailure, runQuestion } from "../../../lib/python-demo-runner";

export const runtime = "nodejs";
export const POST = createQuestionPost(
  question => runQuestion(question), cause => cause instanceof DemoFailure ? cause.status : 502,
);
