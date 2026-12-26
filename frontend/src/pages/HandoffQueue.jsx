import { useState } from "react";
import { api } from "../api";
import { useApiData } from "../useApiData";
import { PriorityPill } from "../components/StatusPill";
import Page from "../components/Page";
import CaseReply from "../components/CaseReply";
import { issueLabel, when } from "../format";

const RANK = { critical: 0, high: 1, medium: 2, low: 3 };

export default function HandoffQueue() {
  const { data, error, loading, refresh } = useApiData(() => api.getHandoffCases(), [], { pollMs: 5000 });
  const [filter, setFilter] = useState("all");
  const [resolved, setResolved] = useState(null);
  const [failed, setFailed] = useState(null);
  const [open, setOpen] = useState(null);

  async function change(action, item, after) {
    setFailed(null);
    try {
      await action(item.id);
      setResolved(after);
      refresh();
      window.dispatchEvent(new Event("cases-changed"));
    } catch (err) {
      setFailed(err.message);
    }
  }
  const cases = [...(data || [])].sort((a, b) => RANK[a.priority] - RANK[b.priority]);
  const filters = [
    ["all", "All", cases],
    ["pharmacist", "Pharmacist", cases.filter((c) => c.pharmacist_required)],
    ["team", "Support team", cases.filter((c) => !c.pharmacist_required)],
  ];
  const shown = filters.find(([key]) => key === filter)[2];

  return (
    <Page title="Handoff queue" subtitle="Cases that need a person, most urgent first." loading={loading}
      error={error} empty={data && cases.length === 0 && !resolved} emptyText="Nothing needs attention right now.">
      {failed && <div className="error-banner" role="alert">{failed}</div>}
      {resolved && (
        <div className="toast" role="status">
          <span>Case for {resolved.customer_name} marked as resolved.</span>
          <button type="button" onClick={() => change(api.reopenCase, resolved, null)}>Undo</button>
          <button type="button" aria-label="Dismiss" onClick={() => setResolved(null)}>×</button>
        </div>
      )}
      <div className="chips" role="group" aria-label="Filter cases">
        {filters.map(([key, label, list]) => (
          <button key={key} type="button" aria-pressed={filter === key} onClick={() => setFilter(key)}>
            {label} <b>{list.length}</b>
          </button>
        ))}
      </div>
      {shown.length === 0 && (
        <div className="panel empty-state">{cases.length ? "No cases in this group." : "All caught up."}</div>
      )}
      <div className="case-list">
        {shown.map((c) => (
          <article key={c.id} className={`panel case priority-${c.priority}`}>
            <div className="case-head">
              <div>
                <h3>{issueLabel(c.issue_type)}</h3>
                <span className="muted">{c.order_reference} · {when(c.created_at)}</span>
              </div>
              <div className="case-tags">
                {c.staff_replied && <span className="pill pill-replied">Replied</span>}
                {c.pharmacist_required && <span className="pill pill-critical">Pharmacist</span>}
                <PriorityPill value={c.priority} />
              </div>
            </div>
            <ul>{c.ai_summary.split(" | ").map((line, i) => <li key={i}>{line}</li>)}</ul>
            <div className="case-foot">
              <strong>{c.customer_name}</strong>
              <a className="text-link" href={`tel:${c.phone_number}`}>{c.phone_number}</a>
              <button type="button" className="button" aria-expanded={open === c.id}
                onClick={() => setOpen(open === c.id ? null : c.id)}>
                {open === c.id ? "Close chat" : "Reply"}
              </button>
              <button type="button" className="button secondary" onClick={() => change(api.resolveCase, c, c)}>
                Mark resolved
              </button>
            </div>
            {open === c.id && <CaseReply item={c} onSent={refresh} />}
          </article>
        ))}
      </div>
    </Page>
  );
}
