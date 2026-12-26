import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { useApiData } from "../useApiData";
import StatTile from "../components/StatTile";
import Page from "../components/Page";
import { PriorityPill } from "../components/StatusPill";
import { issueLabel, when } from "../format";

const todayIso = () => new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Colombo" });

export default function Dashboard() {
  const [date, setDate] = useState(todayIso);
  const { data, error, loading } = useApiData(() => api.getDailySummary(date), [date], { pollMs: 5000 });

  const queue = useApiData(() => api.getHandoffCases(), [], { pollMs: 5000 });
  const rank = { critical: 0, high: 1, medium: 2, low: 3 };
  const urgent = [...(queue.data || [])].sort((a, b) => rank[a.priority] - rank[b.priority]).slice(0, 5);

  const issues = data && [
    ["Missing items", data.missing_item_count],
    ["Damaged packages", data.damaged_package_count],
    ["Wrong medicine", data.wrong_medicine_count],
    ["Pharmacist needed", data.pharmacist_handoff_count],
  ];
  const most = issues && Math.max(1, ...issues.map(([, n]) => n));

  return (
    <Page title="Dashboard" subtitle="How today's deliveries went." loading={loading} error={error}
      actions={<input type="date" className="field" aria-label="Report date" value={date}
        onChange={(e) => e.target.value && setDate(e.target.value)} />}>
      {data && (
        <>
          <div className="stat-grid">
            <StatTile label="Chats" icon="chat" to="/conversations" value={data.total_calls} />
            <StatTile label="Delivered with no problem" icon="check" to="/conversations" value={data.successful_deliveries} accent="good" />
            <StatTile label="Need a person" icon="alert" to="/handoff-queue" value={data.handoff_required_count} accent="warning" />
            <StatTile label="High priority" icon="flag" to="/handoff-queue" value={data.high_priority_count} accent="critical" />
          </div>
          {queue.data && (
            <section className="panel attention">
              <header>
                <h3>Needs attention</h3>
                <Link className="text-link" to="/handoff-queue">Open the handoff queue →</Link>
              </header>
              {urgent.length === 0 && <p className="muted">All caught up. No open cases.</p>}
              {urgent.map((c) => (
                <Link key={c.id} to="/handoff-queue" className="attention-row">
                  <PriorityPill value={c.priority} />
                  <strong>{c.customer_name}</strong>
                  <span>{issueLabel(c.issue_type)}</span>
                  <span className="muted">{c.order_reference} · {when(c.created_at)}</span>
                </Link>
              ))}
            </section>
          )}
          <div className="columns">
            <section className="panel">
              <h3>Problems reported</h3>
              {issues.map(([label, count]) => (
                <div className="bar-row" key={label}>
                  <span>{label}</span>
                  <span className="bar"><i style={{ width: `${(count / most) * 100}%` }} /></span>
                  <strong>{count}</strong>
                </div>
              ))}
            </section>
            <section className="panel">
              <h3>Summary</h3>
              <p>{data.summary}</p>
            </section>
          </div>
        </>
      )}
    </Page>
  );
}
