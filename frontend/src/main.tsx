import { useState, useEffect, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Routes,
  Route,
  Link,
  NavLink,
  useParams,
  useLocation,
} from "react-router-dom";
import {
  LayoutDashboard,
  Users,
  Workflow,
  ChartNoAxesCombined,
  ShieldCheck,
  ArrowUpRight,
  Play,
  Check,
  Database,
  RefreshCw,
  ChevronRight,
  Layers,
  MessageCircle,
  Globe,
  Activity,
  Flame,
  Snowflake,
  Sun,
  Inbox,
  UserRoundCheck,
  Send,
  Sparkles,
  Moon,
  Search,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import "./style.css";
import "./studio.css";
type Row = Record<string, any>;
const nav = [
  ["/", "Overview", LayoutDashboard],
  ["/leads", "Leads", Users],
  ["/play", "Incoming Enquiries", Inbox],
  ["/evaluation", "Evaluation", ChartNoAxesCombined],
  ["/system", "System & audit", ShieldCheck],
] as const;
const date = (s: string) =>
  new Date(s.endsWith("Z") || s.includes("+") ? s : s + "Z").toLocaleString(
    "en-IN",
    { dateStyle: "medium", timeStyle: "short" },
  );
const operatorMode = import.meta.env.PROD && window.location.pathname.startsWith("/operator");
const reviewerMode = import.meta.env.PROD && !operatorMode;
let demoSession: Promise<void> | undefined;
async function demoCall(path: string, body?: unknown) {
  const response = await fetch("/api/demo/" + path, {
    method: body === undefined ? "GET" : "POST",
    headers: body === undefined ? {} : {"Content-Type":"application/json", "X-Reviewer-Request":"1"},
    body: body === undefined ? undefined : JSON.stringify(body), cache: "no-store"
  });
  const data = await response.json();
  if (!response.ok) throw Error(typeof data.detail === "string" ? data.detail : "Reviewer service unavailable");
  return data;
}
async function ensureDemoSession() {
  if (!demoSession) demoSession = (async () => {
    const response = await fetch("/api/demo/session", {cache:"no-store"});
    if (response.status === 401) await demoCall("session", {});
    else if (!response.ok) throw Error("Reviewer session unavailable");
  })().catch(e => { demoSession = undefined; throw e; });
  return demoSession;
}
let operatorToken = "";
async function api(path: string, body?: unknown, trace?: string) {
  if (reviewerMode) {
    await ensureDemoSession();
    if (path === "state") return demoCall("state");
    if (path === "evaluation/benchmark") return demoCall("benchmark-metadata");
    if (/^leads\/\d+$/.test(path) && body === undefined) return demoCall(path);
    if (/^leads\/\d+\/(CLOSED|HANDED_OVER|OPTED_OUT)$/.test(path) && body !== undefined) return demoCall(path, body);
    throw Error("Operator actions are unavailable in the public reviewer workspace");
  }
  const headers = {
    ...(operatorToken ? { Authorization: `Bearer ${operatorToken}` } : {}),
    ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
    ...(trace ? { "X-Workflow": trace } : {}),
  };
  const r = await fetch(
    (import.meta.env.VITE_API_URL || "") + "/api/v1/" + path,
    body === undefined
      ? { headers }
      : {
          method: "POST",
          headers,
          body: JSON.stringify(body),
        },
  );
  if (r.status === 401 && operatorToken) {
    operatorToken = "";
    window.dispatchEvent(new Event("operator-logout"));
  }
  const v = await r.json();
  if (!r.ok)
    throw Error(
      typeof v.detail === "string" ? v.detail : "Check the submitted fields",
    );
  return v;
}
function Badge({ v }: { v: string }) {
  return (
    <span className={"badge " + v?.split(" ")[0]}>
      {v?.replaceAll("_", " ")}
    </span>
  );
}
function Panel({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section>
      <h2>{title}</h2>
      {children}
    </section>
  );
}
function Table({ heads, rows }: { heads: string[]; rows: ReactNode[][] }) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {heads.map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {r.map((v, j) => (
                <td key={j}>{v ?? "—"}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {!rows.length && <p className="empty">No records to display</p>}
    </div>
  );
}
function Facts({ data }: { data: Row }) {
  return (
    <dl>
      {Object.entries(data).map(([k, v]) => (
        <div key={k}>
          <dt>{k.replaceAll("_", " ")}</dt>
          <dd>
            {Array.isArray(v)
              ? v.join(" · ") || "—"
              : v && typeof v === "object"
                ? Object.entries(v)
                    .map(([field, n]) => field + " " + (n ?? "—"))
                    .join(" · ") || "—"
                : String(v ?? "Unknown")}
          </dd>
        </div>
      ))}
    </dl>
  );
}
function ProviderTrace({ model }: { model: Row }) {
  const attempts = (model.attempts || []).map((item: any) =>
    Array.isArray(item)
      ? { provider: item[0], failure: item[1] }
      : item,
  );
  const label = (provider: string, profile?: string | number | null) =>
    provider === "gemini" && profile ? `Gemini · Profile ${profile}` :
      provider === "groq" ? "Groq" :
        provider === "ollama" ? "Ollama local" :
          provider === "simulated" || provider === "rules" ? "Deterministic rules" :
            provider || "Unavailable";
  return (
    <div className="providerTrace" aria-label="Provider execution path">
      <div className="providerTraceHead">
        <strong>
          {model.mode === "live"
            ? "LIVE inference"
            : model.provider === "rules"
              ? "Pre-inference guardrail"
              : model.provider === "simulated"
                ? "Offline / mock result"
              : "Workflow mode"}
        </strong>
        <span>{model.prompt || "Qualification"}</span>
      </div>
      {attempts.map((attempt: Row, index: number) => (
        <div className="providerAttempt failed" key={`${attempt.provider}-${attempt.profile || ""}-${index}`}>
          <span>{label(attempt.provider, attempt.profile)}</span>
          <span>{attempt.failure || attempt.status || "Unavailable"}</span>
          {attempt.model && <small>{attempt.model}</small>}
        </div>
      ))}
      <div className={`providerAttempt ${model.provider === "unavailable" ? "failed" : "selected"}`}>
        <span>{label(model.provider, model.profile)}</span>
        <span>
          {model.provider === "unavailable"
            ? "Inference failed"
            : model.provider === "rules"
              ? "No LLM call"
              : model.provider === "simulated"
                ? "Deterministic mock"
                : "Selected"}
        </span>
        {model.model && <small>{model.model}</small>}
      </div>
      {model.mode === "live" && model.provider === "unavailable" && (
        <p role="alert" className="errorNotice">
          LIVE qualification failed. No simulated result was substituted; this lead requires operator review.
        </p>
      )}
      <div className="providerMetrics">
        {model.latency_ms != null && <span>Latency · {model.latency_ms} ms</span>}
        {model.tokens != null && <span>Tokens · {model.tokens}</span>}
        {model.provider === "rules" ? (
          <span>No LLM call · external actions simulated</span>
        ) : model.mode !== "live" ? (
          <span>Simulated workflow</span>
        ) : null}
      </div>
    </div>
  );
}
function Stats({ items }: { items: Row }) {
  return (
    <div className="stats">
      {Object.entries(items).map(([k, v], i) => {
        const Icon =
          [Users, Flame, Sun, Snowflake, Inbox, UserRoundCheck, Send][i] ||
          Activity;
        return (
          <section key={k}>
            <Icon />
            <small>{k}</small>
            <strong>{v}</strong>
          </section>
        );
      })}
    </div>
  );
}
function Providers({ s }: { s: Row }) {
  return (
    <Panel title="Model providers">
      {s.providers.map((p: Row) => (
        <div className="line" key={`${p.name}-${p.profile || "default"}`}>
          <span>
            {p.name === "gemini"
              ? `Gemini · Profile ${p.profile}`
              : p.name === "groq"
                ? "Groq"
                : "Ollama local"}
            <small>{p.model || "No model selected"}</small>
          </span>
          <Badge
            v={
              !p.configured
                ? "Not configured"
                : p.active
                  ? p.state
                  : s.mode !== "live"
                    ? "Live mode inactive"
                    : "Not eligible"
            }
          />
        </div>
      ))}
    </Panel>
  );
}
function Home({ s }: { s: Row }) {
  const l: Row[] = s.leads;
  const count = (k: string) => l.filter((a) => a.score.category === k).length;
  const days = [...Array(7)].map((_, i) => {
    let day = new Date(Date.now() - (6 - i) * 86400000)
      .toISOString()
      .slice(0, 10);
    return {
      day: day.slice(5),
      leads: l.filter((a) => a.created.startsWith(day)).length,
    };
  });
  const colors = ["#6554da", "#d45185", "#008579"];
  const sources = ["website", "instagram", "crm"].map((name) => ({
    name,
    value: l.filter((a) => a.source === name).length,
  }));
  return (
    <>
      <div className="hero">
        <div className="orbit" aria-hidden="true">
          <i />
          <i />
          <i />
          <Sparkles />
        </div>
        <div>
          <small>PREWISE DIGITAL　 /　 SALES INTELLIGENCE</small>
          <h1>Lead operations</h1>
          <p>
            {l.length
              ? count("HOT") +
                (count("HOT") === 1 ? " hot lead · " : " hot leads · ") +
                l.filter((a) => a.route === "review").length +
                " awaiting review"
              : "Track enquiries from first contact to handover."}
          </p>
        </div>
        <Link className="primary" to="/play">
          <Play size={16} /> Run workflow
        </Link>
      </div>
      <Stats
        items={{
          "Total leads": l.length,
          Hot: count("HOT"),
          Warm: count("WARM"),
          Cold: count("COLD"),
          New: l.filter((a) => a.status === "NEW").length,
          "In review": s.review_counts?.open ?? l.filter((a) => a.review?.reason && !a.review?.resolution).length,
          "Simulated sends": s.messages,
        }}
      />
      {!l.length ? (
        <div className="welcome">
          <Workflow size={40} />
          <h2>Follow your first enquiry</h2>
          <p>
            Choose a synthetic case to see the evidence, score and next action.
          </p>
          <Link to="/play">
            Open playground <ArrowUpRight size={16} />
          </Link>
        </div>
      ) : (
        <div className="pair">
          <Panel title="Qualified leads · last 7 days (UTC)">
            <ResponsiveContainer width="100%" height={210}>
              <BarChart data={days}>
                <defs>
                  <linearGradient id="volume" x1="0" y1="0" x2="0" y2="1">
                    <stop stopColor="#6354dd" />
                    <stop offset="1" stopColor="#aaa2fd" />
                  </linearGradient>
                </defs>
                <XAxis dataKey="day" axisLine={false} tickLine={false} />
                <YAxis allowDecimals={false} width={30} />
                <Tooltip />
                <Bar
                  dataKey="leads"
                  maxBarSize={40}
                  background={{ fill: "var(--track)", radius: 8 }}
                  fill="url(#volume)"
                  radius={[8, 8, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </Panel>
          <Panel title="First contact">
            <ResponsiveContainer width="100%" height={155}>
              <PieChart>
                <Pie
                  isAnimationActive={false}
                  data={sources}
                  dataKey="value"
                  innerRadius={47}
                  outerRadius={70}
                >
                  {sources.map((v, i) => (
                    <Cell key={i} fill={colors[i]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
            {sources.map((x, i) => (
              <div key={i} className="line">
                <span>
                  <i className="dot" style={{ background: colors[i] }} />
                  {x.name === "crm" ? "CRM" : x.name}
                </span>
                <b>{x.value}</b>
              </div>
            ))}
          </Panel>
        </div>
      )}
      <div className="pair">
        <Panel title="Recent activity">
          {s.activity.slice(0, 5).map((a: Row) => (
            <div key={a.id} className="line">
              <Link to={"/leads/" + a.lead_id}>
                #{a.lead_id} · {a.detail}
              </Link>
              <small>{date(a.created)}</small>
            </div>
          ))}
          {!l.length && <p>New events will appear here.</p>}
        </Panel>
        <Providers s={s} />
      </div>
    </>
  );
}
function Leads({ s }: { s: Row }) {
  const [filters, set] = useState<Row>({}),
    [page, pageTo] = useState(0);
  function change(k: string, v: string) {
    set({ ...filters, [k]: v });
    pageTo(0);
  }
  const l: Row[] = s.leads.map((a: Row) => ({
    ...a,
    priority: a.score.category,
  }));
  const rows = l
    .filter(
      (a) =>
        [a.name, a.contact, a.id]
          .join(" ")
          .toLowerCase()
          .includes(filters.search?.toLowerCase() || "") &&
        ["priority", "status", "source"].every(
          (k) => !filters[k] || a[k] === filters[k],
        ) && (!filters.review || (filters.review === "In review" ? !!a.review?.reason && !a.review?.resolution : filters.review === "Resolved" ? !!a.review?.resolution && a.review?.resolution !== "Not required" : a.review?.resolution === "Not required")),
    )
    .sort((a, b) =>
      filters.sort === "Score"
        ? b.score.points - a.score.points
        : filters.sort === "Oldest"
          ? a.id - b.id
          : b.id - a.id,
    );
  return (
    <>
      <h1>Lead management</h1>
      <section>
        <div className="toolbar">
          <input
            placeholder="Search name, ID or contact"
            onChange={(e) => change("search", e.target.value)}
          />
          {["source", "priority", "status", "review", "sort"].map((k) => (
            <select
              aria-label={k}
              key={k}
              onChange={(e) => change(k, e.target.value)}
            >
              <option value="">{k === "sort" ? "Newest" : "All " + k}</option>
              {(k === "sort"
                ? ["Score", "Oldest"]
                : k === "review"
                  ? ["In review", "Resolved", "Not required"]
                : [...new Set(l.map((a) => a[k]))]
              ).map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          ))}
        </div>
        <Table
          heads={["Lead", "Source", "Priority", "Score", "Status", "Review", "Created"]}
          rows={rows.slice(page * 10, page * 10 + 10).map((a) => [
            <Link to={"/leads/" + a.id}>
              {a.name || "Lead #" + a.id}
              <small>{a.contact}</small>
            </Link>,
            a.source,
            <Badge v={a.priority} />,
            a.score.points,
            <Badge v={a.status} />,
            a.review?.resolution === "Not required" ? "Not required" : a.review?.resolution ? `Resolved · ${a.review.resolution}` : a.review?.reason ? <Badge v="In review" /> : "—",
            date(a.created),
          ])}
        />
        <div className="toolbar">
          <button disabled={!page} onClick={() => pageTo(page - 1)}>
            Previous
          </button>
          {page + 1} / {Math.ceil(rows.length / 10) || 1}
          <button
            disabled={rows.length <= page * 10 + 10}
            onClick={() => pageTo(page + 1)}
          >
            Next
          </button>
        </div>
      </section>
    </>
  );
}
function Result({ r }: { r: Row }) {
  const decision = r.decision ?? r.events?.[0]?.result?.decision;
  return (
    <div className="pair">
      <Panel title="Qualification">
        <Facts data={r.profile} />
      </Panel>
      <Panel title="Decision">
        <h1>
          {r.score.points} <Badge v={r.score.category} />
        </h1>
        <p>{r.score.reason}</p>
        {decision && (
          <>
            <h2>Workflow decision</h2>
            <p>{decision.explanation}</p>
            <Facts
              data={{
                intent: decision.intent,
                evidence: decision.intent_evidence ?? "Unavailable",
                extraction_confidence: decision.extraction_confidence,
                intent_confidence: decision.intent_confidence ?? "Unavailable",
                decision_confidence: decision.decision_confidence,
              }}
            />
          </>
        )}
        <Facts
          data={{
            ...r.score.signals,
            ...(!decision ? { confidence: r.score.confidence } : {}),
            rubric: r.score.version,
            route: r.route,
            status: r.status,
            reason: r.reason || "—",
          }}
        />
      </Panel>
    </div>
  );
}
function Detail({ refresh }: { refresh: () => void }) {
  const { id } = useParams(),
    [r, set] = useState<Row>(),
    [err, error] = useState("");
  function reload() {
    api("leads/" + id)
      .then(set)
      .catch((e) => error(e.message));
  }
  useEffect(reload, [id]);
  if (!r) return <p>{err || "Loading history…"}</p>;
  return (
    <>
      <Link to="/leads">← All leads</Link>
      <h1>{r.profile.name || "Lead #" + id}</h1>
      <div className="toolbar">
        {r.actions.map((a: string) => (
          <button
            key={a}
            onClick={async () => {
              if (confirm("Change this lead to " + a + "?"))
                try {
                  await api("leads/" + id + "/" + a, {});
                  reload();
                  refresh();
                } catch (e) {
                  error(String(e));
                }
            }}
          >
            {a === "CLOSED" && r.reviews?.some((review: Row) => !review.resolution) ? "Resolve review & close" : a.replaceAll("_", " ")}
          </button>
        ))}
      </div>
      {err}
      <Result r={r} />
      <Panel title="Original events & model output">
        {r.events.map((a: Row) => (
          <details key={a.id}>
            <summary>
              {date(a.created)} · {a.result.model.provider} · {a.raw.event_id}
            </summary>
            <pre>{JSON.stringify(a, null, 2)}</pre>
          </details>
        ))}
      </Panel>
      <Panel title="Follow-ups">
        <Table
          heads={["Message", "Delivery", "Booking"]}
          rows={r.messages.map((a: Row) => [a.message, a.state, a.booking])}
        />
      </Panel>
      <Panel title="Human review">
        <Table
          heads={["Reason", "Resolution"]}
          rows={r.reviews.map((a: Row) => [a.reason, a.resolution || "Open"])}
        />
      </Panel>
      <Panel title="Activity & transitions">
        {r.activity.map((a: Row) => (
          <div className="line" key={a.id}>
            {a.detail}
            <small>{date(a.created)}</small>
          </div>
        ))}
      </Panel>
    </>
  );
}
function ConnectSource({ close, refresh }: Row) {
  const [source, setSource] = useState("website");
  const [fields, setFields] = useState<Row>({});
  const [secrets, setSecrets] = useState<Row>({});
  const [notice, setNotice] = useState("");
  const definitions: Record<string, string[]> = {
    website: ["name","domain","form_name","endpoint","auth","origins","success_url"],
    instagram: ["app_id","business_id","page_id","callback","permissions"],
    crm: ["name","base_url","auth","webhook_url","record_mapping","field_mapping"],
  };
  const secretFields: Record<string, string[]> = { website: ["token"], instagram: ["app_secret","access_token","verify_token"], crm: ["token"] };
  useEffect(() => {
    setFields({}); setSecrets({}); setNotice("");
    api("source-setup/" + source).then((r) => setFields(r.fields || {})).catch((e) => setNotice(String(e)));
  }, [source]);
  async function save() {
    try {
      const r = await api("source-setup/" + source, { fields, secrets });
      setSecrets({}); setNotice(r.status + " · " + r.detail); refresh();
    } catch (e) { setNotice(String(e)); }
  }
  const endpoints: Record<string,string> = { website:"/api/v1/ingest/website", instagram:"/api/v1/integrations/instagram/webhook", crm:"/api/v1/ingest/crm" };
  return <Panel title="Connect Source">
    <p>Configure server-side intake. Credentials stay on the server. A verified inbound event establishes connection status.</p>
    <select aria-label="Connection source" value={source} onChange={(e) => setSource(e.target.value)}>
      <option value="website">Connect Website</option><option value="instagram">Connect Instagram</option><option value="crm">Connect CRM</option>
    </select>
    <p>Endpoint · {location.origin}{endpoints[source]}</p>
    {definitions[source].map((key) => <label key={key}>{key.replaceAll("_"," ")}
      <input value={fields[key] || ""} onChange={(e) => setFields({ ...fields, [key]: e.target.value })} />
    </label>)}
    {secretFields[source].map((key) => <label key={key}>{key.replaceAll("_"," ")} · server secret
      <input type="password" autoComplete="new-password" value={secrets[key] || ""} onChange={(e) => setSecrets({ ...secrets, [key]: e.target.value })} />
    </label>)}
    <button className="primary" onClick={save}>Save configuration</button>
    <button onClick={async () => { try { const r = await api("source-setup/" + source); setNotice("Saved configuration loaded · " + Object.values(r.secrets_configured).filter(Boolean).length + " server credentials configured. Verify using an authenticated inbound event."); } catch (e) { setNotice(String(e)); } }}>Check configuration</button>
    <button onClick={close}>Close</button>
    {notice && <p role="status">{notice}</p>}
    <details><summary>Integration example</summary><pre>{JSON.stringify({event_id:"example-104",name:"Alex",email:"alex@example.com",enquiry:"Need SEO",consent:true},null,2)}</pre><p>Send server-side with the configured token header. Instagram requires Meta webhook verification and signature validation.</p></details>
  </Panel>;
}
function PlayPage({ s, refresh }: Row) {
  const stages = [
    "Capture",
    "Normalize",
    "Deduplicate",
    "Qualify",
    "Store",
    "Score",
    "Route",
    "Act",
  ];
  const [progress, track] = useState<Row>({});
  const [source, setSource] = useState("all");
  const [statusFilter, setStatusFilter] = useState("All statuses");
  const [connect, setConnect] = useState(false);
  const queue: Row[] = s.incoming_queue.filter((item: Row) => (source === "all" || item.source === source) && (statusFilter === "All statuses" || item.status === statusFilter));
  const [c, choose] = useState(queue[0] || s.incoming_queue[0]),
    [busy, wait] = useState(false),
    [result, set] = useState<Row>(),
    [err, error] = useState("");
  const custom = (changes: Row) => {
    choose({
      ...c,
      text: msg,
      name: c.name ?? c.raw?.name,
      email: c.email ?? c.raw?.email,
      ...changes,
      id: null,
    });
    set(undefined);
    error("");
  };
  async function run() {
    wait(true);
    error("");
    set(undefined);
    const id = c.key || `prewise-recording:${c.id}:${crypto.randomUUID()}`;
    const trace = crypto.randomUUID();
    track({ stage: "Capture", retrying: !!err });
    const timer = setInterval(
      () =>
        api("progress/" + trace)
          .then(track)
          .catch(() => {}),
      400,
    );
    choose({ ...c, key: id });
    try {
      const r = await api(
        "ingest/" + (c.source === "website" ? "website-simulated" : c.source + "-simulated"),
        c.source !== "instagram"
          ? { ...(c.source === "crm" ? { crm_id: c.crm_id || "sample-" + id } : {}), event_id: id, enquiry: c.text, email: c.email || null, name: c.name || null, company: c.company || null, consent: c.consent ?? null, simulation: true }
          : { sender: c.sender || "demo", email: c.email || null, event_id: id, message: { text: c.text }, simulation: true },
        trace,
      );
      set(r);
      refresh();
    } catch (e) {
      error(String(e));
    } finally {
      clearInterval(timer);
      wait(false);
    }
  }
  const msg = c.text ?? c.raw.enquiry ?? c.raw.message.text;
  return (
    <>
      <h1>Incoming Enquiries</h1>
      <p>
        Synthetic data only ·{" "}
        {s.mode === "mock" ? "Simulated qualification" : "Live provider mode"} ·
        Delivery simulated
      </p>
      <div className="flowPanel">
        <div className="flowHeader">
          <span>
            <Workflow /> Event pipeline
          </span>
          <span role="status">
            {err
              ? "Failed"
              : busy
                ? (progress.retrying ? "Retrying · " : "Processing · ") +
                  (progress.stage || "Capture")
                : result
                  ? result.replay
                    ? "Saved decision"
                    : result.route === "review"
                      ? "Review required"
                      : result.route === "delivery failed"
                        ? "Delivery failed"
                        : "Completed"
                  : "Ready"}
          </span>
        </div>
        <div className="pipeline">
          {stages.map((v, i) => (
            <div
              key={i}
              style={{ animationDelay: i * 65 + "ms" }}
              className={
                result?.replay
                  ? ""
                  : result && i === 7 && result.route === "delivery failed"
                    ? "failed"
                    : result || (busy && stages.indexOf(progress.stage) > i)
                      ? "done"
                      : busy && progress.stage === v
                        ? "pulse"
                        : ""
              }
            >
              <span>
                {result?.replay ? (
                  "–"
                ) : result && i === 7 && result.route === "delivery failed" ? (
                  "!"
                ) : result || (busy && stages.indexOf(progress.stage) > i) ? (
                  <Check size={17} />
                ) : (
                  i + 1
                )}
              </span>
              {v}
            </div>
          ))}
        </div>
      </div>
      <div className="pair">
        <Panel title="Incoming enquiry">
          <fieldset disabled={busy}>
            <div className="toolbar sourceTabs" aria-label="Enquiry source">
              {["all","website","instagram","crm"].map((v) => <button className={source === v ? "active" : ""} key={v} onClick={() => setSource(v)}>
                {v === "all" ? "All Sources" : v === "crm" ? "CRM" : v[0].toUpperCase() + v.slice(1)}
              </button>)}
              <button onClick={() => setConnect(!connect)}>Connect Source</button>
            </div>
            {connect && <ConnectSource close={() => setConnect(false)} refresh={refresh} />}
            <select aria-label="Status filter" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              {["All statuses","Pending","Processed","In Review","Failed","Resolved"].map(v => <option key={v}>{v}</option>)}
            </select>
            <div className="inboxTable"><Table heads={["Enquiry","Source","Preview","Received","Status","Contact",""]} rows={queue.map((a: Row) => [
              a.id, a.source, a.text, date(a.received), <Badge v={a.status} />, a.contact,
              <button onClick={() => { choose(a); set(undefined); error(""); }}>Select {a.id}</button>
            ])} /></div>
            <p>Selected · {c.id || "Custom enquiry"} · {c.source}</p>
            {c.source === "crm" && (
              <label>
                CRM record ID · simulator
                <input
                  placeholder="Auto-generated"
                  value={c.crm_id || ""}
                  onChange={(e) =>
                    custom({ crm_id: e.target.value, key: null })
                  }
                />
              </label>
            )}
            {c.source !== "instagram" &&
              ["name", "email", "phone", "company"].map((k) => (
                <label key={k}>
                  {k}
                  <input
                    value={c[k] ?? c.raw?.[k] ?? ""}
                    onChange={(e) => custom({ [k]: e.target.value, key: null })}
                  />
                </label>
              ))}
            <label>
              Message
              <textarea
                maxLength={4000}
                value={msg}
                onChange={(e) => custom({ text: e.target.value, key: null })}
              />
            </label>
            <button
              className="primary"
              disabled={busy || !msg.trim()}
              onClick={run}
            >
              <Play />
              {busy
                ? "Processing…"
                : err
                  ? "Retry event"
                  : result
                    ? "Replay event"
                    : "Run workflow"}
            </button>
          </fieldset>
        </Panel>
        <Panel title="Execution trace">
          {err ? (
            <p role="alert">Failed · {err}</p>
          ) : result ? (
            <>
              <div className="decisionCard">
                <strong>
                  {result.score.points}
                  <small> / 100</small>
                </strong>
                <Badge v={result.score.category} />
              </div>
              <Badge
                v={
                  result.route === "delivery failed"
                    ? "Delivery failed"
                    : result.route === "review"
                      ? "Human review required"
                      : result.replay
                        ? "Replay"
                        : "Completed"
                }
              />
              <Facts
                data={{
                  provider: result.model.provider,
                  model: result.model.model || "—",
                  profile: result.model.profile || "—",
                  confidence: Math.round(result.profile.confidence * 100) + "%",
                  event: result.event,
                  duplicate: result.duplicate,
                  route: result.route,
                }}
              />
              <ProviderTrace model={result.model} />
              <Link to={"/leads/" + result.id}>
                Open lead <ChevronRight />
              </Link>
            </>
          ) : (
            <div className="empty">
              <Activity />
              {busy
                ? (progress.retrying ? "Retrying · " : "Processing · ") +
                  (progress.stage || "Capture")
                : "Waiting for input"}
            </div>
          )}
            {c.source === "instagram" && <label>Instagram sender ID<input value={c.sender || ""} onChange={(e) => custom({ sender: e.target.value, key: null })} /></label>}
            {c.source === "website" && <label className="consentLine"><input type="checkbox" checked={!!c.consent} onChange={(e) => custom({ consent: e.target.checked, key: null })} /> I agree to be contacted about this enquiry.</label>}
        </Panel>
      </div>
      {result && (
        <>
          <Result r={result} />
          <Panel title="Final JSON">
            <pre>{JSON.stringify(result, null, 2)}</pre>
          </Panel>
        </>
      )}
    </>
  );
}

function ReviewerPlay({ s, refresh }: Row) {
  const [connections, setConnections] = useState<Record<string, boolean>>(() => {
    try { return JSON.parse(sessionStorage.getItem("prewise-sim-sources") || "null") || {website:true, instagram:true, crm:true}; }
    catch { return {website:true, instagram:true, crm:true}; }
  });
  const [connectSource, setConnectSource] = useState("website");
  const [showConnect, setShowConnect] = useState(false);
  const [statusFilter, setStatusFilter] = useState("All statuses");
  const [source, setSource] = useState("all");
  const [selected, select] = useState("hot");
  const [result, setResult] = useState<Row>();
  const [busy, wait] = useState(false);
  const [stage, setStage] = useState("");
  const [err, error] = useState("");
  const queue: Row[] = s.incoming_queue.filter((a: Row) => (source === "all" || a.source === source) && (statusFilter === "All statuses" || a.status === statusFilter));
  const current = queue.find(a => a.id === selected) || queue[0];
  function toggleConnection() {
    const next = {...connections, [connectSource]: !connections[connectSource]};
    setConnections(next);
    sessionStorage.setItem("prewise-sim-sources", JSON.stringify(next));
  }
  async function run() {
    if (!current || !connections[current.source]) return;
    wait(true); error(""); setResult(undefined); setStage("Capture");
    let timer: ReturnType<typeof setInterval> | undefined;
    try {
      const created = await demoCall("run", {sample_id:current.id});
      timer = setInterval(() => demoCall("runs/" + created.id).then((r: Row) => setStage(r.stage)).catch(() => {}), 1000);
      const execution = await demoCall("runs/" + created.id + "/execute", {});
      if (execution.result) setResult({...execution.result, profile:execution.result.event_profile});
      if (execution.state === "failed") error("Live qualification failed. No successful inference is implied.");
      await refresh();
    } catch (e) { error(String(e)); }
    finally { if (timer) clearInterval(timer); wait(false); }
  }
  const stages = ["Capture","Normalize","Deduplicate","Qualify","Store","Score","Route","Act"];
  return <>
    <h1>Incoming Enquiries</h1><p>Synthetic source simulators · Live qualification · Outbound actions simulated</p>
    <div className="flowPanel"><div className="flowHeader"><span><Workflow /> Event pipeline</span><span role="status">{busy ? "Processing · " + stage : result ? "Completed" : "Ready"}</span></div>
      <div className="pipeline">{stages.map((v,i) => <div key={v} className={result ? "done" : busy && v === stage ? "pulse" : ""}><span>{result ? <Check size={17}/> : i+1}</span>{v}</div>)}</div>
    </div>
    <div className="pair"><Panel title="Incoming enquiry">
      <div className="toolbar sourceTabs">{["all","website","instagram","crm"].map(v => <button key={v} disabled={busy} className={source===v ? "active":""} onClick={() => {setSource(v); select(s.incoming_queue.find((a: Row) => v==="all" || a.source===v)?.id); setResult(undefined);}}>{v==="all" ? "All Sources" : v==="crm" ? "CRM" : v[0].toUpperCase()+v.slice(1)}</button>)}</div>
      <button disabled={busy} onClick={() => setShowConnect(!showConnect)}>Connect Source</button>
      {showConnect && <div className="sourceSetupCard">
        <h2>Connect Source</h2>
        <p>Choose a source to view its connection requirements.</p>
        <label>Source<select value={connectSource} onChange={e => setConnectSource(e.target.value)}>
          <option value="website">Website</option><option value="instagram">Instagram</option><option value="crm">CRM</option>
        </select></label>
        <h3>Live connection requirements</h3>
        <ul>{({
          website: ["Website form URL and allowed origin", "WEBSITE_INGEST_TOKEN for server authentication", "Configure the form to send consent and a unique event ID"],
          instagram: ["Meta app ID and Instagram business account ID", "META_APP_SECRET and META_VERIFY_TOKEN", "Configure the Meta webhook callback and subscribe to messages"],
          crm: ["CRM endpoint and field mapping", "CRM_INGEST_TOKEN for authenticated inbound requests", "Configure the CRM webhook to send a unique event ID"]
        } as Record<string,string[]>)[connectSource].map(item => <li key={item}>{item}</li>)}</ul>
        <p>Set credentials in the Vercel project’s server-side environment variables and redeploy. Never enter keys into the public demo. A verified inbound event confirms the live connection.</p>
        <h3>Demo simulator</h3>
        <p role="status">{connectSource === "instagram" ? "Instagram" : connectSource.toUpperCase()} · {connections[connectSource] ? "Simulator connected" : "Simulator disconnected"}</p>
        <button className="primary" disabled={busy} onClick={toggleConnection}>{connections[connectSource] ? "Disconnect" : "Connect"} {connectSource === "instagram" ? "Instagram" : connectSource.toUpperCase()} simulator</button>
        <button onClick={() => setShowConnect(false)}>Close</button>
      </div>}
      <label>Status<select value={statusFilter} onChange={e => {setStatusFilter(e.target.value); setResult(undefined);}}>
        {["All statuses","Pending","Processed","In Review","Failed"].map(v => <option key={v}>{v}</option>)}
      </select></label>
      <Table heads={["Ticket number","Source","Status",""]} rows={queue.map(a => [a.title,a.source,<Badge v={a.status}/>,<button disabled={busy} onClick={() => {select(a.id);setResult(undefined);error("");}}>Select {a.title}</button>])}/>
      {current && <><p>Selected ticket · {current.title} · {current.source}</p><label>Message<textarea readOnly value={current.text}/></label>
      {!connections[current.source] && <p>Connect this source simulator to run the ticket.</p>}
      <button className="primary" disabled={busy || !connections[current.source]} onClick={run}><Play/> {busy ? "Processing…" : "Run workflow"}</button></>}
    </Panel><Panel title="Execution trace">
      {err && <p role="alert">{err}</p>}
      {result ? <><div className="decisionCard"><strong>{result.score.points}<small> / 100</small></strong><Badge v={result.score.category}/></div>
        <ProviderTrace model={result.model}/><p>{result.decision?.explanation}</p>
        <Link to={"/leads/"+result.id}>Open lead <ChevronRight/></Link></> : <p>{busy ? "Processing · " + stage : "Waiting for input"}</p>}
    </Panel></div>
    {result && <><Result r={result}/><Panel title="Final JSON"><pre>{JSON.stringify(result,null,2)}</pre></Panel></>}
  </>;
}
function ReviewerSystem({ s }: Row) {
  return <><h1>System & audit</h1><div className="pair"><Providers s={s}/>
    <Panel title="Environment"><Facts data={{database:s.database, connection:s.database_status, mode:"Live inference", delivery:"Simulation only", access:"Public synthetic reviewer session"}}/></Panel></div>
    <Panel title="Source connections"><Table heads={["Source","Status","Scope"]} rows={s.source_connections.map((a: Row) => [a.source,a.status,a.detail])}/></Panel>
    <Panel title="Decision log"><Table heads={["Time","Lead","Provider","Model","Route"]} rows={s.audit.map((a: Row) => [date(a.created),<Link to={"/leads/"+a.lead_id}>#{a.lead_id}</Link>,a.model?.provider,a.model?.model,a.route])}/></Panel>
  </>;
}
function System({ s, act }: Row) {
  return (
    <>
      <h1>System & audit</h1>
      <Panel title="Gemini credential profile">
        <p>
          Choose one configured profile for this server session. Hosted access
          requires separate free-tier verification for that profile and model.
        </p>
        <select
          aria-label="Gemini profile"
          value={s.profiles.find((p: Row) => p.active)?.id || "1"}
          onChange={(e) => act("profile/" + e.target.value)}
        >
          {s.profiles.map((p: Row) => (
            <option key={p.id} value={p.id} disabled={!p.configured}>
              {p.name}
              {p.configured ? ` · ${p.model}${p.eligible ? " · eligible" : " · disabled"}` : " · No key"}
            </option>
          ))}
        </select>
      </Panel>
      <div className="pair">
        <Providers s={s} />
        <Panel title="Environment">
          <Database />
          <Facts
            data={{
              database: s.database,
              connection: s.database_status || "Unknown",
              mode: s.mode,
              provider_order: "Groq → Gemini 1 → Gemini 2 → Gemini 3 → Ollama",
              prompts: "v1 / v2 / v3",
              delivery: "Simulation only",
            }}
          />
        </Panel>
      </div>
      <Panel title="Real source connections">
        <p>These indicators reflect server configuration, not a successful end-to-end source handshake. Secrets stay on the server and are never rendered here.</p>
        <Table heads={["Source", "Configuration", "Endpoint", "Setup / limitation"]} rows={(s.source_connections || []).map((item: Row) => [item.source, <Badge v={item.status} />, item.endpoint, item.detail])} />
        <details><summary>Website form setup</summary><p>Embed ordinary name, email, optional company, message and consent fields on your site; post from your own server-side form handler to <code>/api/v1/ingest/website</code>. Set <code>WEBSITE_INGEST_TOKEN</code> and <code>WEBSITE_ALLOWED_ORIGINS</code> on the Prewise server. Include explicit contact consent. Do not put the token in browser JavaScript; use a server proxy. Use a stable unique <code>event_id</code> when retrying the same submission.</p><pre>{JSON.stringify({event_id:"web-evt-104",name:"Alex",email:"alex@example.com",company:"Example Co",enquiry:"Need SEO next month",consent:true},null,2)}</pre></details>
        <details><summary>Meta Instagram setup</summary><p>Store <code>META_APP_ID</code>, <code>META_VERIFY_TOKEN</code>, <code>META_APP_SECRET</code> and any required <code>META_ACCESS_TOKEN</code> on the server. Configure the callback URL above, subscribe to message webhooks, and verify the Meta app handshake independently. Inbound signed events are supported; outbound Instagram messaging is not implemented. The UI does not claim a live connection until verified source traffic is received.</p></details>
        <details><summary>CRM setup</summary><p>Generic inbound REST/webhook adapter. Set the CRM name, API base URL and authentication choice in your server-side integration notes; set the server-only <code>CRM_INGEST_TOKEN</code> and optional <code>CRM_FIELD_MAP</code> in Prewise configuration. Callback URL is <code>/api/v1/ingest/crm</code>. Supported inbound records contain contact and enquiry fields; retries must retain the event ID. The inbound API token is the only implemented authentication option. CRM-specific signatures, remote connection testing and outbound upsert are not implemented.</p></details>
      </Panel>
      <Panel title="Integration event history">
        <details>
          <summary>CRM intake · API setup</summary>
          <p>
            Set CRM_INGEST_TOKEN on the server. Send a unique event ID for each
            enquiry. Use the same ID for retries. The Playground simulator
            requires no secret.
          </p>
          <pre>
            {"POST /api/v1/ingest/crm\nX-CRM-Token: <server token>\nContent-Type: application/json\n\n" +
              JSON.stringify(
                {
                  event_id: "event-101",
                  crm_id: "contact-14",
                  name: "Alex",
                  email: "alex@example.com",
                  enquiry: "Need SEO next month",
                },
                null,
                2,
              )}
          </pre>
        </details>
        <Table
          heads={[
            "Name",
            "Type",
            "Configuration",
            "Health",
            "Last event",
            "Setup",
          ]}
          rows={s.integrations.map((a: Row) => [
            a.name,
            a.type,
            a.configured ? "Configured" : "Not configured",
            a.state,
            a.last && date(a.last),
            a.setup,
          ])}
        />
      </Panel>
      <Panel title="Recovery queue">
        <Table
          heads={["Event", "Failure", "Status", "Action"]}
          rows={[
            ...s.pending.map((id: number) => [
              id,
              "Pending storage",
              "pending",
              <button onClick={() => act("recover/" + id)}>Recover</button>,
            ]),
            ...s.errors.map((a: Row) => [
              a.event_id,
              a.kind,
              a.state,
              a.state === "open" && (
                <button onClick={() => act("retry/" + a.id)}>Retry</button>
              ),
            ]),
          ]}
        />
      </Panel>
      <Panel title="Decision log">
        <Table
          heads={["Time", "Lead", "Provider", "Model", "Prompt", "Route"]}
          rows={s.audit.map((a: Row) => [
            date(a.created),
            <Link to={"/leads/" + a.lead_id}>#{a.lead_id}</Link>,
            a.model.provider,
            a.model.model,
            a.model.prompt,
            a.route,
          ])}
        />
      </Panel>
    </>
  );
}
function Evaluation({ s, act }: Row) {
  const [benchmark, setBenchmark] = useState<Row>();
  useEffect(() => { api("evaluation/benchmark").then(setBenchmark).catch(() => setBenchmark(undefined)); }, []);
  const records: Row[] = s.evaluation_records || [];
  return (
    <>
      <h1>Evaluation centre</h1>
      <Panel title="Persisted workflow evaluation records">
        <p>One record per completed workflow, including provider and prompt, extraction validation, deterministic decision, route, latency/tokens when available, fallback attempts, and persistence state. These operational records are not an accuracy benchmark.</p>
        <Table heads={["Timestamp · event", "Source", "Provider · model", "Prompt", "Validated extraction", "Score", "Route · outcome", "Scenario check", "Performance", "Persistence"]} rows={records.map((r: Row) => [<><small>{r.timestamp ? date(r.timestamp) : "Historical record"}</small><b>{r.event_id}</b><small>{r.execution_id}</small></>, r.source, [r.provider, r.model].filter(Boolean).join(" · "), r.prompt || r.prompt_version, <details><summary>{r.schema_valid ? "Pydantic valid" : "Validation unavailable"}</summary><pre>{JSON.stringify(r.extraction, null, 2)}</pre></details>, r.score ? `${r.score.points}/100 · ${r.score.category} · ${Math.round((r.confidence ?? r.score.confidence ?? 0) * 100)}%` : "—", <>{r.route} · {r.outcome || "—"} · {r.review_state}</>, r.recording_assessment ? <Badge v={r.recording_assessment.status} /> : "Operational record · no expected label", [r.latency_ms != null ? `${r.latency_ms} ms` : "latency n/a", r.total_tokens != null ? `${r.input_tokens ?? "?"}/${r.output_tokens ?? "?"}/${r.total_tokens} tokens in/out/total` : "tokens n/a", r.fallbacks?.length ? `${r.fallbacks.length} prior attempts` : "no fallback"].join(" · "), r.persistence || "persisted"])} />
      </Panel>
      <Panel title="Controlled benchmark comparison">
        <p>
          {benchmark ? `${benchmark.case_count} labelled fixtures · ${Object.entries(benchmark.groups || {}).map(([k,v]) => `${k}: ${v}`).join(" · ")}` : "Benchmark metadata unavailable"} · {s.mode} mode
        </p>
        <p>
          Labelled fixtures and expected outcomes stay in this section. Running a controlled batch is a separate operator action; this page does not start evaluations automatically. Synthetic mock runs make no provider requests.
        </p>
        {s.mode === "mock" && (
          <button
            className="primary"
            onClick={() =>
              confirm("Run the offline benchmark against labelled synthetic cases? This creates evaluation records in the selected test database.") &&
              act("evaluate")
            }
          >
            <Play /> Run mock evaluation
          </button>
        )}
      </Panel>
      {s.report?.runs?.map((r: Row) => (
        <Panel key={r.prompt} title={s.report.provider + " · " + r.prompt}>
          <Stats items={r.metrics} />
          <Table
            heads={[
              "Actual ↓ / predicted →",
              "HOT",
              "WARM",
              "COLD",
              "Precision",
              "Recall",
            ]}
            rows={r.classes.map((v: Row, i: number) => [
              v.label,
              ...r.matrix[i],
              v.precision,
              v.recall,
            ])}
          />
          <h2>Failure analysis</h2>
          {r.failures.length
            ? r.failures.map((a: Row) => (
                <p key={a.id}>
                  {a.id} · {a.errors.join(", ")}
                </p>
              ))
            : "No mismatches recorded"}
        </Panel>
      )) || <p>No aggregate benchmark run recorded yet. Individual workflow records above remain available.</p>}
    </>
  );
}
function App() {
  const [dark, toggle] = useState(localStorage.getItem("theme") === "dark");
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    localStorage.setItem("theme", dark ? "dark" : "light");
  }, [dark]);
  const [s, set] = useState<Row>(),
    [err, error] = useState(""),
    [busy, wait] = useState(false);
  const path = useLocation().pathname;
  async function refresh() {
    try {
      set(await api("state"));
      error("");
    } catch {
      error("Cannot load operations data. Check API and database migrations.");
    }
  }
  async function act(path: string) {
    wait(true);
    try {
      await api(path, {});
      await refresh();
    } catch (e) {
      error(String(e));
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    refresh();
    window.scrollTo(0, 0);
  }, [path]);
  return (
    <>
      <aside>
        <div className="brand">
          <Layers />
          prewise
        </div>
        <small>WORKSPACE</small>
        <nav>
          {nav.map(([url, title, Icon]) => (
            <NavLink end={url === "/"} key={url} to={url}>
              <Icon />
              {title}
            </NavLink>
          ))}
        </nav>
        <footer>
          Prewise Digital<small>{reviewerMode ? "Public reviewer demo · Synthetic data" : "Lead operations"}</small>
        </footer>
      </aside>
      <main>
        <header>
          <b>
            Workspace /{" "}
            {nav.find(([url]) => path === url)?.[1] || "Lead detail"}
          </b>
          <div className="toolbar">
            {operatorToken && <button onClick={async () => {
              const token = operatorToken;
              window.dispatchEvent(new Event("operator-logout"));
              try {
                await fetch((import.meta.env.VITE_API_URL || "") + "/auth/logout", {
                  method: "POST", headers: { Authorization: `Bearer ${token}` },
                });
              } catch { /* The local session is already cleared. */ }
            }}>Log out</button>}
            <Link to="/leads" aria-label="Find leads">
              <Search />
            </Link>
            <button aria-label="Switch theme" onClick={() => toggle(!dark)}>
              {dark ? <Sun /> : <Moon />}
            </button>
            <Badge
              v={reviewerMode ? "LIVE · Reviewer demo" : s?.mode === "mock" ? "Mock mode" : s?.mode || "Loading"}
            />
            <button aria-label="Refresh" onClick={refresh}>
              <RefreshCw />
            </button>
          </div>
        </header>
        <article>
          {err && <p role="alert">{err}</p>}
          {busy && <p role="status">Processing…</p>}
          {s ? (
            <fieldset disabled={busy}>
              <Routes>
                <Route path="/" element={<Home s={s} />} />
                <Route path="/leads" element={<Leads s={s} />} />
                <Route
                  path="/leads/:id"
                  element={<Detail refresh={refresh} />}
                />
                <Route
                  path="/play"
                  element={reviewerMode ? <ReviewerPlay s={s} refresh={refresh} /> : <PlayPage s={s} refresh={refresh} />}
                />
                <Route
                  path="/evaluation"
                  element={<Evaluation s={s} act={act} />}
                />
                <Route path="/system" element={reviewerMode ? <ReviewerSystem s={s} /> : <System s={s} act={act} />} />
              </Routes>
            </fieldset>
          ) : (
            !err && <p>Loading workspace…</p>
          )}
        </article>
      </main>
    </>
  );
}
function OperatorGate() {
  const [authenticated, setAuthenticated] = useState(!import.meta.env.PROD);
  const [message, setMessage] = useState("");
  const [pending, setPending] = useState(false);
  useEffect(() => {
    const logout = () => { operatorToken = ""; setAuthenticated(!import.meta.env.PROD); };
    window.addEventListener("operator-logout", logout);
    return () => window.removeEventListener("operator-logout", logout);
  }, []);
  if (authenticated) return <App />;
  return <main><article><section><h1>Prewise operator login</h1>
    <form onSubmit={async e => {
      e.preventDefault();
      const form = new FormData(e.currentTarget);
      setPending(true); setMessage("");
      try {
        const response = await fetch((import.meta.env.VITE_API_URL || "") + "/auth/login", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email: form.get("email"), password: form.get("password") }),
        });
        if (!response.ok) throw Error();
        const result = await response.json();
        if (!result.access_token) throw Error();
        operatorToken = result.access_token;
        setAuthenticated(true);
      } catch { setMessage("Login failed or authentication is unavailable."); }
      finally { setPending(false); }
    }}>
      <p><label>Email <input name="email" type="email" autoComplete="username" required /></label></p>
      <p><label>Password <input name="password" type="password" autoComplete="current-password" required /></label></p>
      <button disabled={pending}>Log in</button><p role="alert">{message}</p>
    </form></section></article></main>;
}
createRoot(document.getElementById("root")!).render(
  <BrowserRouter basename={operatorMode ? "/operator" : "/"}>
    {reviewerMode ? <App /> : <OperatorGate />}
  </BrowserRouter>,
);
