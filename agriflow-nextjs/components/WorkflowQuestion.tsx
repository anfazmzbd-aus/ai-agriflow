"use client";

import { useRef, useState } from "react";
import HistoricalReport from "./HistoricalReport";
import { isQuestionResult, isValidQuestion, type QuestionResult } from "../lib/question-contract";

export default function WorkflowQuestion() {
  const [question, setQuestion] = useState("");
  const [pending, setPending] = useState(false);
  const [answer, setAnswer] = useState<QuestionResult | null>(null);
  const [status, setStatus] = useState("");
  const [failed, setFailed] = useState(false);
  const inFlight = useRef(false);
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (inFlight.current) return;
    setAnswer(null); setFailed(false);
    if (!isValidQuestion(question)) { setFailed(true); setStatus("Use at most 512 UTF-8 bytes without control characters."); return; }
    inFlight.current = true; setPending(true); setStatus("Planning your question…");
    try {
      const response = await fetch("/api/questions", { method:"POST", cache:"no-store",
        headers:{ "content-type":"application/json" }, body:JSON.stringify({ question }) });
      if (response.status === 409) { setFailed(true); setStatus("A workflow is already running. Try again."); return; }
      if (response.status === 504) { setFailed(true); setStatus("The question timed out. Please try again."); return; }
      if (response.status !== 200) throw new Error("Question failed");
      const value: unknown = await response.json();
      if (!isQuestionResult(value)) throw new Error("Invalid response");
      setAnswer(value); setStatus("Question processed.");
    } catch { setFailed(true); setStatus("The question could not be completed. Please try again."); }
    finally { inFlight.current = false; setPending(false); }
  }
  const result = answer?.result;
  return <section className="dry-spell-panel question-panel" aria-labelledby="question-title" aria-busy={pending}>
    <span className="eyebrow">OFFLINE QUESTION SELECTION · FIXED CATALOG</span>
    <h2 id="question-title">Ask AgriFlow</h2>
    <p>Ask about the available Colombo historical window, or request a default or alternate fictional briefing. No forecasts.</p>
    <form onSubmit={submit}>
      <label htmlFor="workflow-question">Your question</label>
      <textarea id="workflow-question" aria-describedby="question-help" value={question} disabled={pending}
        onChange={event => { setQuestion(event.target.value); setAnswer(null); setStatus(""); setFailed(false); }}/>
      <p id="question-help">Up to 512 UTF-8 bytes. Try: Show Colombo rainfall for 2020-01-01 through 2020-01-07.</p>
      <button className="button" type="submit" disabled={pending}>Submit question</button>
    </form>
    <p role={failed ? "alert" : "status"} aria-live="polite">{status}</p>
    {answer && <div className="question-answer">
      <p className="question-decision">Decision: {answer.decision.outcome === "execute" ? "Execute workflow" : answer.decision.outcome === "clarify" ? "Clarification needed" : "Unsupported request"}</p>
      {answer.decision.workflow_id && <p>Workflow: {answer.decision.workflow_id}</p>}
      <p className="question-reason">{answer.decision.reason}</p>
      {result && "report" in result && <HistoricalReport report={result.report}/>}
      {result && "briefing" in result && <pre className="dry-spell-result">{result.briefing}</pre>}
    </div>}
  </section>;
}
