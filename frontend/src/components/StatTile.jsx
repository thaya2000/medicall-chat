import { Link } from "react-router-dom";
import Icon from "./Icon";

export default function StatTile({ label, value, accent = "plain", icon, to }) {
  return (
    <Link className={`stat-tile accent-${accent}`} to={to}>
      <span className="stat-icon"><Icon name={icon} size={20} /></span>
      <span className="stat-label">{label}</span>
      <span className="stat-value">{value}</span>
    </Link>
  );
}
