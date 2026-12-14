import { isHistoricalResult, type HistoricalResult } from "./historical-result.ts";

export const MAX_QUESTION_BYTES = 512;
export type QuestionResult = {
  schema_version: 1;
  decision: { outcome: "execute" | "clarify" | "unsupported"; workflow_id: string | null; reason: string };
  result: HistoricalResult | { briefing: string } | null;
};
const object = (v: unknown): v is Record<string, unknown> => !!v && typeof v === "object" && !Array.isArray(v);
export function isValidQuestion(value: unknown): value is string {
  return typeof value === "string" && value.isWellFormed() &&
    new TextEncoder().encode(value).length <= MAX_QUESTION_BYTES &&
    Array.from(value).every(char => {
      const code = char.charCodeAt(0);
      return (code >= 32 && (code < 127 || code > 159)) || code === 9 || code === 10 || code === 13;
    });
}
export function isQuestionResult(value: unknown): value is QuestionResult {
  if (!object(value) || value.schema_version !== 1 || !object(value.decision)) return false;
  const d = value.decision;
  if (typeof d.reason !== "string" || !d.reason.trim() || new TextEncoder().encode(d.reason).length > 512) return false;
  if (d.outcome === "clarify" || d.outcome === "unsupported") return d.workflow_id === null && value.result === null;
  if (d.outcome !== "execute") return false;
  if (d.workflow_id === "agriflow.historical_rainfall") return isHistoricalResult(value.result);
  if (d.workflow_id !== "agriflow.dry_spell" && d.workflow_id !== "agriflow.dry_spell.alternate") return false;
  return object(value.result) && Object.keys(value.result).length === 1 &&
    typeof value.result.briefing === "string" && value.result.briefing.length > 0;
}
