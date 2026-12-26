import { useState } from "react";
import { api } from "../api";
import { useApiData } from "../useApiData";
import { PriorityPill } from "../components/StatusPill";
import Search from "../components/Search";
import Page from "../components/Page";
import { issueLabel, matches, when } from "../format";

/** Splits "Customer: ...\nAssistant: ..." into messages, keeping wrapped lines together. */
function messages(transcript) {
  const list = [];
  for (const line of (transcript || "").split("\n")) {
    const match = line.match(/^(Customer|Assistant|Staff): (.*)$/);
    if (match) list.push({ from: match[1].toLowerCase(), text: match[2] });
    else if (list.length) list[list.length - 1].text += `\n${line}`;
    else if (line) list.push({ from: "customer", text: line });
  }
  return list;
}

export default function Conversations() {
  const calls = useApiData(() => api.getCalls(), [], { pollMs: 5000 });
  const customers = useApiData(() => api.getCustomers(), []);
  const orders = useApiData(() => api.getOrders(), []);
  const analyses = useApiData(() => api.getAnalyses(), [], { pollMs: 5000 });
  const all = [calls, customers, orders, analyses];

  const names = Object.fromEntries((customers.data || []).map((c) => [c.id, c.full_name]));
  const refs = Object.fromEntries((orders.data || []).map((o) => [o.id, o.order_reference]));
  const results = Object.fromEntries((analyses.data || []).map((a) => [a.call_log_id, a]));

  const [query, setQuery] = useState("");
  const shown = (calls.data || []).filter((c) =>
    matches(query, names[c.customer_id], refs[c.order_id], c.transcript));

  return (
    <Page title="Conversations" subtitle="Every customer chat. Select one to read it."
      actions={<Search value={query} onChange={setQuery} label="Search conversations" />}
      loading={all.some((r) => r.loading)} error={all.find((r) => r.error)?.error}
      empty={calls.data?.length === 0} emptyText="No conversations yet.">
      <div className="panel list">
        {shown.length === 0 && <div className="empty-state">No conversation matches your search.</div>}
        {shown.map((call) => {
          const result = results[call.id];
          return (
            <details key={call.id}>
              <summary>
                <span className="who">
                  <strong>{names[call.customer_id] || "Customer"}</strong>
                  <span className="muted">{refs[call.order_id]} · {when(call.call_started_at)}</span>
                </span>
                {result && <span>{issueLabel(result.issue_type)}</span>}
                {result && <PriorityPill value={result.priority} />}
              </summary>
              <div className="transcript">
                {messages(call.transcript).map((m, i) => (
                  <div key={i} className={`line ${m.from}`}>{m.text}</div>
                ))}
              </div>
            </details>
          );
        })}
      </div>
    </Page>
  );
}
