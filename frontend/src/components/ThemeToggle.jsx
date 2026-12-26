import { useState } from "react";
import Icon from "./Icon";

/** Switches between light and dark. Until first used, the device's own setting applies. */
export default function ThemeToggle({ className = "" }) {
  const [theme, setTheme] = useState(() => document.documentElement.dataset.theme);
  const next = theme === "dark" ? "light" : "dark";

  function toggle() {
    document.documentElement.dataset.theme = next;
    localStorage.setItem("medicall-theme", next);
    setTheme(next);
  }

  return (
    <button type="button" className={`theme-toggle ${className}`} onClick={toggle}
      aria-label={`Switch to ${next} mode`} title={`Switch to ${next} mode`}>
      <Icon name={next === "dark" ? "moon" : "sun"} />
    </button>
  );
}
