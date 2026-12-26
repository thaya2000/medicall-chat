import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { useApiData } from "../useApiData";

const WHO = { customer: "Customer", assistant: "Assistant", staff: "Team" };

/** The customer's chat inside a case, with a box to answer them. */
export default function CaseReply({ item, onSent }) {
  const { data, error, refresh } = useApiData(() => api.getCaseChat(item.id), [item.id], { pollMs: 4000 });
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [failed, setFailed] = useState(null);
  const list = useRef(null);
  const count = data?.messages.length;

  useEffect(() => {
    if (list.current) list.current.scrollTop = list.current.scrollHeight;
  }, [count]);

  async function send(e) {
    e.preventDefault();
    if (!text.trim() || sending) return;
    setSending(true);
    setFailed(null);
    try {
      await api.replyToCase(item.id, text.trim());
      setText("");
      refresh();
      onSent();
    } catch (err) {
      setFailed(err.message);
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="case-reply">
      <div className="case-thread" ref={list}>
        {data?.messages.map((m, i) => (
          <div key={i} className={`line ${m.from}`}><small>{WHO[m.from]}</small>{m.text}</div>
        ))}
      </div>
      {(failed || error) && <p className="chat-error" role="alert">{failed || error}</p>}
      <form onSubmit={send}>
        <textarea rows={2} value={text} maxLength={500} aria-label={`Reply to ${item.customer_name}`}
          placeholder="Write to the customer…" onChange={(e) => setText(e.target.value)} />
        <button type="submit" className="button" disabled={!text.trim() || sending}>Send</button>
      </form>
    </div>
  );
}
