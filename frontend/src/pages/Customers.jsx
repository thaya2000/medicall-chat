import { useState } from "react";
import { api } from "../api";
import { useApiData } from "../useApiData";
import Search from "../components/Search";
import Page from "../components/Page";
import { matches, when } from "../format";

export default function Customers() {
  const { data, error, loading } = useApiData(() => api.getCustomers(), []);

  const [query, setQuery] = useState("");
  const shown = (data || []).filter((c) => matches(query, c.full_name, c.phone_number, c.email));

  return (
    <Page title="Customers" subtitle="Everyone who has an order with you." loading={loading} error={error}
      actions={<Search value={query} onChange={setQuery} label="Search customers" />}
      empty={data?.length === 0} emptyText="No customers yet.">
      <div className="panel table-wrap">
        <table>
          <thead>
            <tr><th>Name</th><th>Phone</th><th>Email</th><th>Language</th><th>Country</th><th>Added</th></tr>
          </thead>
          <tbody>
            {shown.map((c) => (
              <tr key={c.id}>
                <td className="nowrap"><strong>{c.full_name}</strong></td>
                <td className="nowrap" data-label="Phone">{c.phone_number}</td>
                <td data-label="Email">{c.email || "—"}</td>
                <td data-label="Language">{c.language}</td>
                <td data-label="Country">{c.country || "—"}</td>
                <td className="nowrap muted" data-label="Added">{when(c.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {shown.length === 0 && <div className="empty-state">No customer matches your search.</div>}
      </div>
    </Page>
  );
}
