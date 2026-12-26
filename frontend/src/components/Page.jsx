/** Page heading with the shared loading, error and empty states. */
export default function Page({ title, subtitle, actions, loading, error, empty, emptyText, children }) {
  return (
    <>
      <header className="page-head">
        <div>
          <h2>{title}</h2>
          <p>{subtitle}</p>
        </div>
        {actions}
      </header>
      {error && <div className="error-banner" role="alert">Could not load this page: {error}</div>}
      {loading && <div className="empty-state" role="status">Loading…</div>}
      {!loading && empty && <div className="panel empty-state">{emptyText}</div>}
      {!loading && !empty && children}
    </>
  );
}
