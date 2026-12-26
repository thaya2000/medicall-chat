import Icon from "./Icon";

export default function Search({ value, onChange, label }) {
  return (
    <label className="search">
      <Icon name="search" size={16} />
      <input type="search" value={value} placeholder={label} aria-label={label}
        onChange={(e) => onChange(e.target.value)} />
    </label>
  );
}
