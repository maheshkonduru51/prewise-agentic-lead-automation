import { useEffect, useState } from "react";
import "./reviewer.css";

type Sample = { id: string; title: string; enquiry: string };
type Run = { id: string; sample_id: string; state: string; stage: string; result?: Record<string, any> };
async function call(path: string, body?: unknown) {
  const response = await fetch("/api/demo/" + path, {
    method: body === undefined ? "GET" : "POST",
    headers: body === undefined ? {} : { "Content-Type": "application/json", "X-Reviewer-Request": "1" },
    body: body === undefined ? undefined : JSON.stringify(body),
    cache: "no-store",
  });
  if (!response.ok) throw Error(response.status === 429 ? "Demo limit reached. Please try later." : "Demo service unavailable or session expired.");
  return response.json();
}
export default function ReviewerWorkspace() {
  const [samples, setSamples] = useState<Sample[]>([]);
  const [selected, select] = useState("hot");
  const [runs, setRuns] = useState<Run[]>([]);
  const [busy, setBusy] = useState(false);
  const [stage, setStage] = useState("");
  const [error, setError] = useState("");
  const [ready, setReady] = useState(false);
  const [tab, setTab] = useState("Overview");
  const [benchmark, setBenchmark] = useState<any>(null);
  async function start() {
    setReady(false); setError("");
    try { await call("session", {}); setRuns([]); setReady(true); }
    catch (e) { setError(String(e)); }
  }
  useEffect(() => {
    call("samples").then(setSamples).catch(e => setError(String(e)));
    call("benchmarks").then(setBenchmark).catch(() => {});
    void (async () => {
      try {
        const response = await fetch("/api/demo/session", { cache: "no-store" });
        if (response.status === 401) { await start(); return; }
        if (!response.ok) throw Error("Unable to resume session");
        setRuns(await call("evaluations")); setReady(true);
      } catch (e) { setError(String(e)); }
    })();
  }, []);
  async function run() {
    setBusy(true); setError(""); setStage("Queued");
    let timer: ReturnType<typeof setInterval> | undefined;
    try {
      const created = await call("run", { sample_id: selected });
      timer = setInterval(() => {
        call("runs/" + created.id).then((r: Run) => setStage(r.stage)).catch(() => {});
      }, 1200);
      const result = await call("runs/" + created.id + "/execute", {});
      setRuns(old => [result, ...old]);
      if (result.state === "failed") setError("The workflow could not complete. No successful AI result is implied.");
    } catch (e) { setError(String(e)); }
    finally { if (timer) clearInterval(timer); setBusy(false); setStage(""); }
  }
  const current = runs[0]?.result;
  const count = (category: string) => runs.filter(r => r.result?.score?.category === category).length;
  return <main className="reviewer">
    <div className="reviewer-banner">
      <div className="reviewer-mark">P</div>
      <div><div className="reviewer-eyebrow">PREWISE DIGITAL · REVIEWER WORKSPACE</div>
        <h1>Lead operations</h1><p>Explore live qualification with synthetic enquiries.</p></div>
      <span className="reviewer-badge">● Public demo</span>
    </div>
    <nav className="reviewer-nav">
      {["Overview","Session leads","Evaluation","Audit"].map(t => <button key={t} onClick={() => setTab(t)} aria-pressed={tab===t}>{t}</button>)}
    </nav>
    {error && <p className="reviewer-alert" role="alert">{error}</p>}
    {tab === "Overview" && <>
      <div className="reviewer-stats">
        {[["Session runs",runs.length],["Hot",count("HOT")],["Warm",count("WARM")],["Cold",count("COLD")]].map(([label,value]) =>
          <div key={label}><small>{label}</small><strong>{value}</strong></div>)}
      </div>
      <section className="reviewer-card">
        <div className="reviewer-eyebrow">WORKFLOW PLAYGROUND</div><h2>Incoming enquiries</h2>
        <label>Choose a synthetic sample
          <select value={selected} onChange={e => select(e.target.value)}>
            {samples.map(s => <option key={s.id} value={s.id}>{s.title}</option>)}
          </select>
        </label>
        <div className="reviewer-message">{samples.find(s => s.id === selected)?.enquiry}</div>
        <div className="reviewer-actions"><button className="reviewer-primary" disabled={!ready || busy} onClick={run}>Run live workflow</button>
          <button disabled={busy} onClick={start}>Start new session</button></div>
        {busy && <p role="status">Processing · {stage}</p>}
        <small>Outbound actions are simulated. Repeat a sample to replay it, or choose Duplicate after Hot to test identity matching.</small>
      </section>
      {runs[0] && <section className="reviewer-card"><div className="reviewer-eyebrow">LATEST EXECUTION</div>
        <h2>Workflow result</h2><p>State · {runs[0].state}</p>
        {current && <>
          <div className="reviewer-result"><strong>{current.score?.category} · {current.score?.points}/100</strong>
            <span>Route · {current.route}</span><span>Status · {current.status}</span></div>
          <p>{current.decision?.explanation}</p>
          <p>Provider · {current.model?.provider} &nbsp; Model · {current.model?.model || "N/A"}</p>
          <p>Duplicate · {current.duplicate ? "Yes" : "No"} &nbsp; Replay · {current.replay ? "Yes" : "No"} &nbsp; Outbound · simulated only</p>
          <details><summary>Extracted fields</summary><pre>{JSON.stringify(current.event_profile,null,2)}</pre></details>
          <details><summary>Score and confidence</summary><pre>{JSON.stringify({score:current.score,decision:current.decision},null,2)}</pre></details>
          <details><summary>Provider usage</summary><pre>{JSON.stringify(current.model,null,2)}</pre></details>
        </>}
      </section>}
    </>}
    {tab === "Session leads" && <section className="reviewer-card"><h2>Session leads</h2>
      {runs.map(r => <div className="reviewer-row" key={r.id}><b>{r.sample_id}</b><span>{r.result?.score?.category || r.state} · {r.result?.route || "—"}</span></div>)}
      {!runs.length && <p>Run a sample to populate this session.</p>}</section>}
    {tab === "Evaluation" && <section className="reviewer-card"><h2>Session evaluations</h2>
      {runs.map(r => <div className="reviewer-row" key={r.id}><b>{r.sample_id}</b><span>{r.state} · {r.result?.score?.category || "—"}</span></div>)}
      <h2>Historical offline benchmark</h2><p>Rule simulation, 36 fixtures per version. These metrics do not measure live model quality.</p>
      {benchmark?.runs?.map((r: any) => <div className="reviewer-row" key={r.prompt}><b>{r.prompt}</b><span>Accuracy {r.metrics.Accuracy} · Routing {r.metrics.Routing}</span></div>)}
    </section>}
    {tab === "Audit" && <section className="reviewer-card"><h2>Session audit</h2>
      {runs.map(r => <div className="reviewer-row" key={r.id}><b>{r.sample_id}</b><span>{r.state} · {r.result?.route || "—"} · {r.result?.model?.provider || "—"}</span></div>)}
      <p>Only this reviewer session is shown.</p></section>}
  </main>;
}
