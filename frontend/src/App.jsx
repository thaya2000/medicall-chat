import { useEffect, useState } from "react";
import { NavLink, Route, Routes } from "react-router-dom";
import { api, auth } from "./api";
import { useApiData } from "./useApiData";
import Icon from "./components/Icon";
import ThemeToggle from "./components/ThemeToggle";
import Chat from "./pages/Chat";
import Dashboard from "./pages/Dashboard";
import Customers from "./pages/Customers";
import Orders from "./pages/Orders";
import Conversations from "./pages/Conversations";
import HandoffQueue from "./pages/HandoffQueue";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: "dash", end: true },
  { to: "/customers", label: "Customers", icon: "people" },
  { to: "/orders", label: "Orders", icon: "box" },
  { to: "/conversations", label: "Conversations", icon: "chat" },
  { to: "/handoff-queue", label: "Handoff queue", icon: "alert" },
];

const Brand = () => (
  <div className="brand">
    <span aria-hidden="true">+</span>
    <strong>MediCall</strong>
  </div>
);

function SignIn({ onSignIn }) {
  const [key, setKey] = useState("");
  return (
    <div className="sign-in-page">
      <ThemeToggle className="corner" />
      <form className="panel sign-in" onSubmit={(e) => { e.preventDefault(); auth.set(key.trim()); onSignIn(); }}>
        <Brand />
        <div>
          <h2>Staff sign in</h2>
          <p className="muted">Enter your staff key to continue.</p>
        </div>
        <label>
          Staff key
          <input type="password" className="field" autoFocus required value={key}
            onChange={(e) => setKey(e.target.value)} />
        </label>
        <button type="submit" className="button">Sign in</button>
      </form>
    </div>
  );
}

function Sidebar() {
  const { data, refresh } = useApiData(() => api.getHandoffCases(), [], { pollMs: 10000 });

  useEffect(() => {
    window.addEventListener("cases-changed", refresh);
    return () => window.removeEventListener("cases-changed", refresh);
  }, [refresh]);

  return (
    <aside className="sidebar">
      <div className="side-head">
        <Brand />
        <ThemeToggle />
      </div>
      <nav>
        {NAV_ITEMS.map((item) => (
          <NavLink key={item.to} to={item.to} end={item.end}
            className={({ isActive }) => (isActive ? "active" : "")}>
            <Icon name={item.icon} />
            {item.label}
            {item.to === "/handoff-queue" && data?.length > 0 && (
              <span className="count" aria-label={`${data.length} open cases`}>{data.length}</span>
            )}
          </NavLink>
        ))}
      </nav>
      <button type="button" className="sign-out" onClick={auth.clear}><Icon name="out" /> Sign out</button>
    </aside>
  );
}

function Staff() {
  const [signedIn, setSignedIn] = useState(() => Boolean(auth.get()));

  useEffect(() => {
    const signedOut = () => setSignedIn(false);
    window.addEventListener("staff-signed-out", signedOut);
    return () => window.removeEventListener("staff-signed-out", signedOut);
  }, []);

  if (!signedIn) return <SignIn onSignIn={() => setSignedIn(true)} />;

  return (
    <div className="app-shell">
      <Sidebar />
      <main className="main-content">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/customers" element={<Customers />} />
          <Route path="/orders" element={<Orders />} />
          <Route path="/conversations" element={<Conversations />} />
          <Route path="/handoff-queue" element={<HandoffQueue />} />
        </Routes>
      </main>
    </div>
  );
}

function App() {
  return (
    <Routes>
      <Route path="/chat/:token" element={<Chat />} />
      <Route path="/*" element={<Staff />} />
    </Routes>
  );
}

export default App;
