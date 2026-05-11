"use client";

import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Brain,
  CheckCircle2,
  GitBranch,
  Lock,
  Network,
  Radar,
  ShieldCheck,
  Sparkles,
  Users,
  Workflow
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";

const API = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

const views = [
  "employee",
  "manager",
  "leadership",
  "timeline",
  "workgraph",
  "conflicts",
  "risk",
  "backpressure",
  "decisions",
  "reliability",
  "admin"
];

const users = [
  { label: "Employee - Vishal", email: "vishal@demo.com" },
  { label: "Manager - Priya", email: "manager@demo.com" },
  { label: "Leadership - CTO", email: "cto@demo.com" },
  { label: "Admin", email: "admin@demo.com" }
];

export default function Home() {
  const [userEmail, setUserEmail] = useState("admin@demo.com");
  const [view, setView] = useState("leadership");
  const [dashboard, setDashboard] = useState<any>({});
  const [timeline, setTimeline] = useState<any[]>([]);
  const [workgraph, setWorkgraph] = useState<any>({ nodes: [], edges: [] });
  const [conflicts, setConflicts] = useState<any[]>([]);
  const [risk, setRisk] = useState<any[]>([]);
  const [backpressure, setBackpressure] = useState<any[]>([]);
  const [decisions, setDecisions] = useState<any[]>([]);
  const [standup, setStandup] = useState<any>(null);
  const [reliability, setReliability] = useState<any>(null);
  const [admin, setAdmin] = useState<any>({});
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");

  async function request(path: string, options: RequestInit = {}) {
    const res = await fetch(`${API}${path}`, options);
    const text = await res.text();
    let data: any = {};
    try {
      data = text ? JSON.parse(text) : {};
    } catch {
      data = { raw: text };
    }
    if (!res.ok) {
      throw new Error(data.detail || data.raw || "Request failed");
    }
    return data;
  }

  async function seed() {
    setLoading(true);
    setMessage("");
    try {
      const data = await request("/api/integrations/sync/mock?reset=true", { method: "POST" });
      setMessage(`Seeded ${data.synced} enterprise events.`);
      await loadAll();
    } catch (e: any) {
      setMessage(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function generateBigDataset() {
    setLoading(true);
    try {
      const data = await request(`/api/test-data/generate?user_email=admin@demo.com`, { method: "POST" });
      setMessage(`Generated evaluation dataset: ${data.processed_events} new events.`);
      await loadAll();
    } catch (e: any) {
      setMessage(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function generateStandup() {
    try {
      const data = await request(`/api/ai/generate-standup?user_email=${encodeURIComponent(userEmail)}`, { method: "POST" });
      setStandup(data);
      setMessage("Generated proof-backed standup.");
    } catch (e: any) {
      setMessage(e.message);
    }
  }

  async function loadDashboard() {
    let endpoint = "/api/dashboard/employee";
    if (view === "manager") endpoint = "/api/dashboard/manager";
    if (view === "leadership") endpoint = "/api/dashboard/leadership";
    if (["employee", "manager", "leadership"].includes(view)) {
      const data = await request(`${endpoint}?user_email=${encodeURIComponent(userEmail)}`);
      setDashboard(data);
    }
  }

  async function loadAll() {
    const safe = async (fn: () => Promise<any>) => {
      try { return await fn(); } catch { return null; }
    };

    await safe(loadDashboard);
    const t = await safe(() => request(`/api/timeline?user_email=${encodeURIComponent(userEmail)}`));
    if (t) setTimeline(t.timeline || []);

    const wg = await safe(() => request(`/api/workgraph?user_email=${encodeURIComponent(userEmail)}`));
    if (wg) setWorkgraph(wg);

    const c = await safe(() => request(`/api/conflicts?user_email=${encodeURIComponent(userEmail)}`));
    if (c) setConflicts(c.conflicts || []);

    const r = await safe(() => request(`/api/risk-map?user_email=${encodeURIComponent(userEmail)}`));
    if (r) setRisk(r.risk_map || []);

    const bp = await safe(() => request(`/api/backpressure?user_email=${encodeURIComponent(userEmail)}`));
    if (bp) setBackpressure(bp.backpressure || []);

    const dec = await safe(() => request(`/api/decisions?user_email=${encodeURIComponent(userEmail)}`));
    if (dec) setDecisions(dec.decisions || []);

    const rel = await safe(() => request(`/api/ai/reliability?user_email=${encodeURIComponent(userEmail)}`));
    if (rel) setReliability(rel);

    const policies = await safe(() => request(`/api/admin/policies?user_email=${encodeURIComponent(userEmail)}`));
    const audit = await safe(() => request(`/api/admin/audit-logs?user_email=${encodeURIComponent(userEmail)}`));
    const integrations = await safe(() => request(`/api/admin/integrations?user_email=${encodeURIComponent(userEmail)}`));
    setAdmin({ policies, audit, integrations });
  }

  useEffect(() => {
    loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userEmail, view]);

  const tasks = dashboard.tasks || [];
  const statusData = useMemo(() => {
    const statuses = ["done", "blocked", "in_review", "in_progress"];
    return statuses.map((status) => ({
      name: status.replace("_", " "),
      value: tasks.filter((t: any) => t.status === status).length
    }));
  }, [tasks]);

  const riskChart = risk.map((r) => ({ name: r.project, score: r.score }));

  return (
    <main className="min-h-screen">
      <div className="grid min-h-screen lg:grid-cols-[280px_1fr]">
        <aside className="border-r bg-white p-5 lg:sticky lg:top-0 lg:h-screen">
          <div className="mb-6 flex items-center gap-3">
            <div className="rounded-2xl bg-slate-950 p-3 text-white">
              <Workflow className="h-6 w-6" />
            </div>
            <div>
              <h1 className="font-bold">WorkGraph AI OS</h1>
              <p className="text-xs text-slate-500">Enterprise Build</p>
            </div>
          </div>

          <select className="mb-3 w-full rounded-2xl border p-3 text-sm" value={userEmail} onChange={(e) => setUserEmail(e.target.value)}>
            {users.map((u) => <option key={u.email} value={u.email}>{u.label}</option>)}
          </select>

          <button onClick={seed} className="mb-3 w-full rounded-2xl bg-slate-950 p-3 text-sm font-semibold text-white">
            {loading ? "Loading..." : "Seed Enterprise Data"}
          </button>

          <button onClick={generateBigDataset} className="mb-5 w-full rounded-2xl bg-blue-600 p-3 text-sm font-semibold text-white">
            Generate AI Eval Dataset
          </button>

          <nav className="grid gap-2">
            {views.map((v) => (
              <button
                key={v}
                onClick={() => setView(v)}
                className={`rounded-2xl px-4 py-3 text-left text-sm font-medium capitalize ${view === v ? "bg-slate-950 text-white" : "bg-slate-100 text-slate-700 hover:bg-slate-200"}`}
              >
                {v.replace("_", " ")}
              </button>
            ))}
          </nav>
        </aside>

        <section className="p-4 md:p-8">
          <Hero message={message} onStandup={generateStandup} onRefresh={loadAll} />

          {["employee", "manager", "leadership"].includes(view) && (
            <>
              <Cards cards={dashboard.cards || []} />
              <div className="grid gap-6 xl:grid-cols-2">
                <Panel title="Task Status" icon={<BarChart3 />}>
                  <div className="h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={statusData}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="name" />
                        <YAxis allowDecimals={false} />
                        <Tooltip />
                        <Bar dataKey="value" />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </Panel>

                <Panel title="Robust AI Controls" icon={<ShieldCheck />}>
                  <div className="grid gap-3 sm:grid-cols-2">
                    {[
                      "Evidence-first AI",
                      "Confidence scoring",
                      "Permission checked output",
                      "Unsupported claim blocking",
                      "Privacy firewall",
                      "Human feedback loop",
                      "Standup honesty score",
                      "Risky language blocking"
                    ].map((item) => (
                      <div key={item} className="flex items-center gap-2 rounded-2xl border p-3 text-sm">
                        <CheckCircle2 className="h-4 w-4" />
                        {item}
                      </div>
                    ))}
                  </div>
                </Panel>

                <Panel title="Tasks with Proof Coverage" icon={<Brain />}>
                  <TaskList tasks={tasks} />
                </Panel>

                <Panel title="AI Insights" icon={<Sparkles />}>
                  <InsightList insights={dashboard.insights || []} />
                </Panel>
              </div>
            </>
          )}

          {view === "timeline" && (
            <Panel title="Proof-of-Work Timeline" icon={<Activity />}>
              <Timeline items={timeline} />
            </Panel>
          )}

          {view === "workgraph" && (
            <Panel title="WorkGraph Memory" icon={<Network />}>
              <WorkGraphView graph={workgraph} />
            </Panel>
          )}

          {view === "conflicts" && (
            <Panel title="AI Conflict Detector" icon={<AlertTriangle />}>
              <ConflictList conflicts={conflicts} />
            </Panel>
          )}

          {view === "risk" && (
            <div className="grid gap-6 xl:grid-cols-2">
              <Panel title="Enterprise Risk Chart" icon={<Radar />}>
                <div className="h-80">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={riskChart}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="name" />
                      <YAxis />
                      <Tooltip />
                      <Line dataKey="score" />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </Panel>
              <Panel title="Causal Risk Map" icon={<Radar />}>
                <RiskList risk={risk} />
              </Panel>
            </div>
          )}

          {view === "backpressure" && (
            <Panel title="Organizational Backpressure Map" icon={<GitBranch />}>
              <BackpressureList items={backpressure} />
            </Panel>
          )}

          {view === "decisions" && (
            <Panel title="Decision Memory" icon={<Brain />}>
              <DecisionList items={decisions} />
            </Panel>
          )}

          {view === "reliability" && (
            <Panel title="AI Reliability Monitor" icon={<ShieldCheck />}>
              <JsonBlock data={reliability} />
            </Panel>
          )}

          {view === "admin" && (
            <div className="grid gap-6 xl:grid-cols-2">
              <Panel title="Admin Policies" icon={<Lock />}>
                <JsonBlock data={admin.policies} />
              </Panel>
              <Panel title="Integrations" icon={<Network />}>
                <JsonBlock data={admin.integrations} />
              </Panel>
              <Panel title="Audit Logs" icon={<Activity />}>
                <JsonBlock data={admin.audit} />
              </Panel>
            </div>
          )}

          {standup && (
            <div className="mt-6">
              <Panel title="Proof-Backed AI Standup" icon={<Users />}>
                <div className="grid gap-4 md:grid-cols-3">
                  <MiniSection title="Yesterday" items={standup.yesterday} />
                  <MiniSection title="Today" items={standup.today} />
                  <MiniSection title="Blockers" items={standup.blockers} />
                </div>
                <div className="mt-4 rounded-2xl bg-slate-100 p-4 text-sm">
                  Honesty Score: <b>{standup.standup_honesty_score}%</b> · Confidence: <b>{standup.confidence}</b> · Status: <b>{standup.status}</b>
                </div>
              </Panel>
            </div>
          )}
        </section>
      </div>
    </main>
  );
}

function Hero({ message, onStandup, onRefresh }: any) {
  return (
    <div className="mb-6 rounded-3xl bg-slate-950 p-6 text-white shadow-xl md:p-8">
      <div className="flex flex-col gap-4 xl:flex-row xl:items-center xl:justify-between">
        <div>
          <p className="mb-2 text-sm text-slate-300">Privacy-safe enterprise execution intelligence</p>
          <h2 className="text-3xl font-bold md:text-5xl">Robust AI WorkGraph Platform</h2>
          <p className="mt-3 max-w-4xl text-slate-300">
            Automatic task fetching, proof timeline, WorkGraph memory, privacy-preserving manager view,
            conflict detection, workload health, decision memory, backpressure map, risk intelligence, and AI reliability.
          </p>
          {message && <p className="mt-3 rounded-2xl bg-white/10 p-3 text-sm">{message}</p>}
        </div>
        <div className="flex flex-col gap-3 sm:flex-row xl:flex-col">
          <button onClick={onStandup} className="rounded-2xl bg-white px-5 py-3 font-semibold text-slate-950">
            Generate Standup
          </button>
          <button onClick={onRefresh} className="rounded-2xl border border-white/30 px-5 py-3 font-semibold text-white">
            Refresh
          </button>
        </div>
      </div>
    </div>
  );
}

function Cards({ cards }: any) {
  return (
    <div className="mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {cards.map((card: any, index: number) => (
        <div key={index} className="rounded-3xl bg-white p-5 shadow">
          <p className="text-sm text-slate-500">{card.label}</p>
          <p className="mt-2 text-3xl font-bold">{String(card.value)}</p>
        </div>
      ))}
    </div>
  );
}

function Panel({ title, icon, children }: any) {
  return (
    <div className="rounded-3xl bg-white p-5 shadow md:p-6">
      <div className="mb-4 flex items-center gap-3">
        <div className="rounded-2xl bg-slate-100 p-2">{icon}</div>
        <h3 className="text-xl font-bold">{title}</h3>
      </div>
      {children}
    </div>
  );
}

function TaskList({ tasks }: any) {
  if (!tasks?.length) return <p className="text-slate-500">No tasks yet. Click Seed Enterprise Data.</p>;
  return (
    <div className="max-h-[520px] space-y-3 overflow-auto pr-1">
      {tasks.map((task: any) => (
        <div key={task.id} className="rounded-2xl border p-4">
          <div className="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
            <div>
              <p className="font-semibold">{task.title}</p>
              <p className="text-sm text-slate-500">{task.project} · {task.owner} · {task.status} · {task.priority}</p>
              <p className="mt-2 text-sm text-slate-600">{task.description}</p>
            </div>
            <div className="flex gap-2 text-xs">
              <span className="rounded-full bg-slate-100 px-3 py-1">{task.evidence_count} proofs</span>
              <span className="rounded-full bg-slate-100 px-3 py-1">conf {task.confidence}</span>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

function InsightList({ insights }: any) {
  if (!insights?.length) return <p className="text-slate-500">No insights yet.</p>;
  return (
    <div className="max-h-[520px] space-y-3 overflow-auto pr-1">
      {insights.map((i: any) => (
        <div key={i.id || i.title} className="rounded-2xl border p-4">
          <p className="font-semibold">{i.title}</p>
          <p className="mt-1 text-sm text-slate-600">{i.content}</p>
          <p className="mt-2 text-xs text-slate-500">Confidence: {i.confidence} · Status: {i.status || "approved"} · Evidence: {i.evidence?.length || 0}</p>
        </div>
      ))}
    </div>
  );
}

function Timeline({ items }: any) {
  if (!items?.length) return <p className="text-slate-500">No timeline yet.</p>;
  return (
    <div className="space-y-3">
      {items.map((item: any) => (
        <div key={item.id} className="rounded-2xl border p-4">
          <p className="font-semibold">{item.title}</p>
          <p className="text-sm text-slate-500">{item.owner} · {item.provider} · {item.event_type} · {new Date(item.event_time).toLocaleString()}</p>
          <p className="mt-2 text-sm">{item.body}</p>
        </div>
      ))}
    </div>
  );
}

function WorkGraphView({ graph }: any) {
  const nodes = graph?.nodes || [];
  const edges = graph?.edges || [];
  return (
    <div className="grid gap-4 xl:grid-cols-2">
      <div>
        <h4 className="mb-3 font-bold">Nodes</h4>
        <div className="max-h-[520px] space-y-2 overflow-auto">
          {nodes.slice(0, 100).map((n: any) => (
            <div key={n.id} className="rounded-2xl border p-3 text-sm">
              <b>{n.type}</b>: {n.label}
            </div>
          ))}
        </div>
      </div>
      <div>
        <h4 className="mb-3 font-bold">Edges</h4>
        <div className="max-h-[520px] space-y-2 overflow-auto">
          {edges.slice(0, 100).map((e: any) => (
            <div key={e.id} className="rounded-2xl border p-3 text-sm">
              {e.source_type}:{e.source_id.slice(0, 12)} → <b>{e.relation}</b> → {e.target_type}:{String(e.target_id).slice(0, 24)}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function ConflictList({ conflicts }: any) {
  if (!conflicts?.length) return <p className="text-slate-500">No conflicts detected yet.</p>;
  return (
    <div className="space-y-3">
      {conflicts.map((c: any) => (
        <div key={c.id} className="rounded-2xl border border-amber-200 bg-amber-50 p-4">
          <p className="font-semibold">{c.severity?.toUpperCase()} · {c.conflict_type}</p>
          <p className="mt-1 text-sm">{c.description}</p>
          <p className="mt-2 text-xs text-slate-500">Evidence items: {c.evidence?.length || 0}</p>
        </div>
      ))}
    </div>
  );
}

function RiskList({ risk }: any) {
  if (!risk?.length) return <p className="text-slate-500">No risk map yet.</p>;
  return (
    <div className="space-y-3">
      {risk.map((r: any) => (
        <div key={r.project} className="rounded-2xl border p-4">
          <p className="font-semibold">{r.project}</p>
          <p className="text-sm text-slate-500">Risk: {r.risk_level} · Score: {r.score} · Confidence: {r.confidence}</p>
          <p className="mt-2 text-sm">Causal chain: {r.causal_chain?.join(" → ")}</p>
          <ul className="mt-2 list-disc pl-5 text-sm">
            {r.recommendations?.map((x: string, idx: number) => <li key={idx}>{x}</li>)}
          </ul>
        </div>
      ))}
    </div>
  );
}

function BackpressureList({ items }: any) {
  if (!items?.length) return <p className="text-slate-500">No backpressure edges yet.</p>;
  return (
    <div className="space-y-3">
      {items.map((b: any) => (
        <div key={b.id} className="rounded-2xl border p-4">
          <p className="font-semibold">{b.waiting_team} → waiting on → {b.blocking_team}</p>
          <p className="text-sm text-slate-600">{b.reason}</p>
          <p className="mt-2 text-xs text-slate-500">Severity: {b.severity}</p>
        </div>
      ))}
    </div>
  );
}

function DecisionList({ items }: any) {
  if (!items?.length) return <p className="text-slate-500">No decisions extracted yet.</p>;
  return (
    <div className="space-y-3">
      {items.map((d: any) => (
        <div key={d.id} className="rounded-2xl border p-4">
          <p className="font-semibold">{d.title}</p>
          <p className="text-sm text-slate-600">Project: {d.project}</p>
          <p className="text-sm text-slate-600">Reason: {d.reason}</p>
          <p className="mt-2 text-xs text-slate-500">Confidence: {d.confidence}</p>
        </div>
      ))}
    </div>
  );
}

function MiniSection({ title, items }: any) {
  return (
    <div className="rounded-2xl border p-4">
      <h4 className="font-bold">{title}</h4>
      <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
        {items?.map((x: string, i: number) => <li key={i}>{x}</li>)}
      </ul>
    </div>
  );
}

function JsonBlock({ data }: any) {
  return (
    <pre className="max-h-[620px] overflow-auto rounded-2xl bg-slate-950 p-4 text-xs text-white">
      {JSON.stringify(data, null, 2)}
    </pre>
  );
}
