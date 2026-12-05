"use client";

import { useRef, useState } from "react";

function isBriefing(value: unknown): value is { briefing: string } {
  if (!value || typeof value !== "object" || Array.isArray(value)) return false;
  const v = value as Record<string, unknown>;
  return v.schema_version === 1 && v.status === "success" &&
    v.workflow === "agriflow.dry_spell" && v.execution === "python" &&
    v.data_mode === "synthetic" && typeof v.briefing === "string";
}

export default function DrySpellBriefing() {
  const inFlight = useRef(false);
  const [pending, setPending] = useState(false);
  const [briefing, setBriefing] = useState<string | null>(null);
  const [status, setStatus] = useState("");
  const [failed, setFailed] = useState(false);

  async function run() {
    if (inFlight.current) return;
    inFlight.current = true;
    setPending(true);
    setBriefing(null);
    setFailed(false);
    setStatus("Running the fictional briefing…");
    try {
      const response = await fetch("/api/demo/dry-spell", {
        method: "POST",
        cache: "no-store",
      });
      if (response.status === 409) {
        setFailed(true);
        setStatus("A fictional briefing is already running. Try again when it finishes.");
        return;
      }
      if (response.status === 504) {
        setFailed(true);
        setStatus("The fictional briefing timed out. You can try again.");
        return;
      }
      if (response.status !== 200) throw new Error("Demo unavailable");
      const data: unknown = await response.json();
      if (!isBriefing(data)) throw new Error("Invalid demo response");
      setBriefing(data.briefing);
      setStatus("Fictional briefing complete.");
    } catch {
      setFailed(true);
      setStatus("The fictional briefing could not be completed. Please try again.");
    } finally {
      inFlight.current = false;
      setPending(false);
    }
  }

  return (
    <section className="dry-spell-panel" aria-labelledby="dry-spell-title" aria-busy={pending}>
      <div className="dry-spell-heading">
        <div>
          <span className="eyebrow">LOCAL WORKFLOW · FICTIONAL DATA</span>
          <h2 id="dry-spell-title">Dry-spell briefing demo</h2>
          <p>Run the local AgriFlow workflow with synthetic rainfall and soil-moisture readings.</p>
        </div>
        <button type="button" className="button" disabled={pending} onClick={run}>
          {pending ? "Running briefing…" : "Run fictional briefing"}
        </button>
      </div>
      <p className={failed ? "dry-spell-status dry-spell-error" : "dry-spell-status"}
        role="status" aria-live="polite" aria-atomic="true">{status}</p>
      {briefing !== null && <p className="dry-spell-result">{briefing}</p>}
    </section>
  );
}
