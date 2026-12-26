import { useState } from "react";
import { api } from "../api";
import { useApiData } from "../useApiData";
import { DeliveryStatusPill } from "../components/StatusPill";
import Search from "../components/Search";
import Page from "../components/Page";
import { matches, when } from "../format";

export default function Orders() {
  const orders = useApiData(() => api.getOrders(), []);
  const customers = useApiData(() => api.getCustomers(), []);
  const [link, setLink] = useState(null);
  const [linkError, setLinkError] = useState(null);
  const [copied, setCopied] = useState(false);
  const [query, setQuery] = useState("");

  const names = Object.fromEntries((customers.data || []).map((c) => [c.id, c.full_name]));

  const shown = (orders.data || []).filter((o) =>
    matches(query, o.order_reference, names[o.customer_id], ...o.items.map((i) => i.medicine_name)));

  async function createLink(order) {
    setLinkError(null);
    setCopied(false);
    try {
      setLink(await api.createChatLink(order.id));
    } catch (err) {
      setLinkError(err.message);
    }
  }

  function copy() {
    // The clipboard only exists on localhost or HTTPS.
    navigator.clipboard?.writeText(link.url).then(() => setCopied(true));
  }

  return (
    <Page title="Orders" subtitle="Medicine orders and their chat links."
      actions={<Search value={query} onChange={setQuery} label="Search orders" />}
      loading={orders.loading || customers.loading} error={orders.error || customers.error}
      empty={orders.data?.length === 0} emptyText="No orders yet.">
      {linkError && <div className="error-banner" role="alert">{linkError}</div>}
      {link && (
        <div className="panel link-panel" role="status">
          <div>
            <strong>Chat link for {link.customer_name} · {link.order_reference}</strong>
            <a className="text-link" href={link.url} target="_blank" rel="noreferrer">{link.url}</a>
          </div>
          <button type="button" className="button" onClick={copy}>{copied ? "Copied" : "Copy"}</button>
        </div>
      )}
      <div className="panel table-wrap">
        <table>
          <thead>
            <tr>
              <th>Order</th><th>Customer</th><th>Items</th><th>Status</th>
              <th className="number">Total</th><th>Delivered</th><th />
            </tr>
          </thead>
          <tbody>
            {shown.map((o) => (
              <tr key={o.id}>
                <td className="nowrap"><strong>{o.order_reference}</strong></td>
                <td className="nowrap" data-label="Customer">{names[o.customer_id]}</td>
                <td data-label="Items">
                  {o.items.map((item) => <div key={item.id}>{item.medicine_name} × {item.quantity}</div>)}
                  {o.prescription_required && <div className="muted">Prescription</div>}
                </td>
                <td data-label="Status"><DeliveryStatusPill value={o.delivery_status} /></td>
                <td className="number" data-label="Total">{Number(o.total_amount).toLocaleString("en-US", { minimumFractionDigits: 2 })}</td>
                <td className="nowrap muted" data-label="Delivered">{when(o.delivery_date)}</td>
                <td className="number">
                  {o.delivery_status === "DELIVERED" && (
                    <button type="button" className="button secondary" onClick={() => createLink(o)}>Get link</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {shown.length === 0 && <div className="empty-state">No order matches your search.</div>}
      </div>
    </Page>
  );
}
