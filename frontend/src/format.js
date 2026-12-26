const ISSUES = {
  no_issue: "All fine",
  missing_item: "Missing item",
  wrong_medicine: "Wrong medicine",
  damaged_package: "Damaged package",
  pharmacist_support: "Health concern",
  refund_or_replacement: "Refund or replacement",
  delivery_delay_feedback: "Late delivery",
  other: "Unclear message",
};

export const issueLabel = (value) => ISSUES[value] || value;

/** "OUT_FOR_DELIVERY" -> "Out for delivery" */
export const words = (value) => {
  const text = String(value).replace(/_/g, " ").toLowerCase();
  return text.charAt(0).toUpperCase() + text.slice(1);
};

export const when = (value) =>
  value
    ? new Date(value).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })
    : "—";

/** True when every typed word appears somewhere in the given values. */
export const matches = (query, ...values) => {
  const text = values.join(" ").toLowerCase();
  return query.toLowerCase().split(/\s+/).every((word) => text.includes(word));
};
