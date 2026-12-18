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
  ["/play", "Playground", Workflow],
  ["/evaluation", "Evaluation", ChartNoAxesCombined],
  ["/system", "System & audit", ShieldCheck],
] as const;
const date = (s: string) =>
  new Date(s.endsWith("Z") || s.includes("+") ? s : s + "Z").toLocaleString(
    "en-IN",
    { dateStyle: "medium", timeStyle: "short" },
  );
async function api(path: string, body?: unknown, trace?: string) {
  const r = await fetch(
    (import.meta.env.VITE_API_URL || "") + "/api/v1/" + path,
    body === undefined
      ? {}
      : {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            ...(trace ? { "X-Workflow": trace } : {}),
          },
          body: JSON.stringify(body),
        },
  );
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
        <div className="line" key={p.name}>
          <span>
            {p.name} {p.profile && "· profile " + p.profile}
            <small>{p.model || "No model selected"}</small>
          </span>
          <Badge
            v={
              !p.configured ? "Not configured" : p.active ? p.state : "Disabled"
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
          "In review": l.filter((a) => a.route === "review").length,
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
        ),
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
          {["source", "priority", "status", "sort"].map((k) => (
            <select
              aria-label={k}
              key={k}
              onChange={(e) => change(k, e.target.value)}
            >
              <option value="">{k === "sort" ? "Newest" : "All " + k}</option>
              {(k === "sort"
                ? ["Score", "Oldest"]
                : [...new Set(l.map((a) => a[k]))]
              ).map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          ))}
        </div>
        <Table
          heads={["Lead", "Source", "Priority", "Score", "Status", "Created"]}
          rows={rows.slice(page * 10, page * 10 + 10).map((a) => [
            <Link to={"/leads/" + a.id}>
              {a.name || "Lead #" + a.id}
              <small>{a.contact}</small>
            </Link>,
            a.source,
            <Badge v={a.priority} />,
            a.score.points,
            <Badge v={a.status} />,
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
            {a.replaceAll("_", " ")}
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
  const [c, choose] = useState(s.cases[0]),
    [busy, wait] = useState(false),
    [result, set] = useState<Row>(),
    [err, error] = useState("");
  const custom = (changes: Row) => {
    choose({
      ...c,
      text: msg,
      name: c.name ?? c.raw.name,
      email: c.email ?? c.raw.email,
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
    const id = c.key || crypto.randomUUID();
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
      const r = await (c.id
        ? api("ingest/replay/" + c.id, {}, trace)
        : api(
            "ingest/" +
              (c.source === "website" ? "website" : c.source + "-simulated"),
            c.source !== "instagram"
              ? {
                  ...(c.source === "crm"
                    ? { crm_id: c.crm_id || "sample-" + id }
                    : {}),
                  event_id: id,
                  enquiry: c.text,
                  email: c.email || null,
                  name: c.name || null,
                }
              : { sender: "demo", event_id: id, message: { text: c.text } },
            trace,
          ));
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
      <h1>Workflow playground</h1>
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
            <select
              aria-label="Synthetic case"
              value={c.id || ""}
              onChange={(e) => {
                choose(
                  s.cases.find((a: Row) => a.id === e.target.value) || {
                    source: "website",
                    text: "",
                    raw: {},
                  },
                );
                set(undefined);
                error("");
              }}
            >
              <option value="">Custom enquiry</option>
              {s.cases.map((a: Row) => (
                <option key={a.id} value={a.id}>
                  {a.id} · {a.group} · {a.source}
                </option>
              ))}
            </select>
            <div className="toolbar">
              {["website", "instagram", "crm"].map((v, i) => (
                <button
                  className={c.source === v ? "active" : ""}
                  key={v}
                  onClick={() => custom({ source: v, text: msg, key: null })}
                >
                  {i === 2 ? <Database /> : i ? <MessageCircle /> : <Globe />}
                  {i === 2 ? "CRM" : v}
                </button>
              ))}
            </div>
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
              ["name", "email"].map((k) => (
                <label key={k}>
                  {k}
                  <input
                    value={c[k] ?? c.raw[k] ?? ""}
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
                  confidence: Math.round(result.profile.confidence * 100) + "%",
                  event: result.event,
                  duplicate: result.duplicate,
                  route: result.route,
                  "failed attempts": result.model.attempts?.length || 0,
                }}
              />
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
          value={s.providers.find((p: Row) => p.name === "gemini")?.profile}
          onChange={(e) => act("profile/" + e.target.value)}
        >
          {s.profiles.map((p: Row) => (
            <option key={p.id} value={p.id} disabled={!p.configured}>
              {p.name}
              {p.configured ? "" : " · No key"}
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
              connection: "OK",
              mode: s.mode,
              prompts: "v1 / v2 / v3",
              delivery: "Simulation only",
            }}
          />
        </Panel>
      </div>
      <Panel title="Integrations">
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
  return (
    <>
      <h1>Evaluation centre</h1>
      <Panel title="Controlled comparison">
        <p>
          {s.cases.length} synthetic events × {s.mode === "mock" ? 3 : 2} prompt
          versions · {s.mode} mode
        </p>
        <p>
          Simulated runs use no model requests. Live comparison pending approval
          via CLI.
        </p>
        {s.mode === "mock" && (
          <button
            className="primary"
            onClick={() =>
              confirm("Run three simulated passes on all cases?") &&
              act("evaluate")
            }
          >
            <Play /> Run mock evaluation
          </button>
        )}
      </Panel>
      {s.report?.runs.map((r: Row) => (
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
      )) || <p>No evaluation recorded yet.</p>}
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
          Prewise Digital<small>Lead operations · Local</small>
        </footer>
      </aside>
      <main>
        <header>
          <b>
            Workspace /{" "}
            {nav.find(([url]) => path === url)?.[1] || "Lead detail"}
          </b>
          <div className="toolbar">
            <Link to="/leads" aria-label="Find leads">
              <Search />
            </Link>
            <button aria-label="Switch theme" onClick={() => toggle(!dark)}>
              {dark ? <Sun /> : <Moon />}
            </button>
            <Badge
              v={s?.mode === "mock" ? "Mock mode" : s?.mode || "Loading"}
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
                  element={<PlayPage s={s} refresh={refresh} />}
                />
                <Route
                  path="/evaluation"
                  element={<Evaluation s={s} act={act} />}
                />
                <Route path="/system" element={<System s={s} act={act} />} />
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
createRoot(document.getElementById("root")!).render(
  <BrowserRouter>
    <App />
  </BrowserRouter>,
);
