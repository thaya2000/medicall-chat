import { useEffect, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api";
import ThemeToggle from "../components/ThemeToggle";
import Icon from "../components/Icon";
import { when } from "../format";
import "../chat.css";

const SUGGESTIONS = [
  ["check", "Yes, everything arrived"],
  ["box", "Something is missing"],
  ["alert", "Something is damaged"],
  ["chat", "I have a question"],
];

const time = (value) => new Date(value).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });

const Avatar = () => <span className="avatar" aria-hidden="true"><Icon name="plus" size={14} /></span>;

export default function Chat() {
  const { token } = useParams();
  const [chat, setChat] = useState(null);
  const [text, setText] = useState("");
  const [pending, setPending] = useState(null);
  const [error, setError] = useState(null);
  const list = useRef(null);
  const input = useRef(null);

  useEffect(() => {
    api.getChat(token).then(setChat).catch((err) => setError(err));
  }, [token]);

  // Pick up replies from the pharmacy team while the page is open.
  const loaded = !!chat;
  useEffect(() => {
    if (!loaded) return undefined;
    const id = setInterval(() => {
      if (document.hidden) return;
      api.getChat(token)
        .then((next) => setChat((now) => (next.messages.length > now.messages.length ? next : now)))
        .catch(() => {});
    }, 4000);
    return () => clearInterval(id);
  }, [token, loaded]);

  const count = chat?.messages.length;
  useEffect(() => {
    if (!pending && !chat?.messages.some((m) => m.from === "customer")) return;
    list.current?.scrollTo({ top: list.current.scrollHeight, behavior: "smooth" });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [count, pending]);

  useEffect(() => {
    if (!pending) input.current?.focus({ preventScroll: true });
  }, [pending]);

  async function send(value) {
    const message = value.trim();
    if (!message || pending) return;
    setPending(message);
    setText("");
    setError(null);
    try {
      setChat(await api.sendChatMessage(token, message));
    } catch (err) {
      setText(message);
      setError(err);
    } finally {
      setPending(null);
    }
  }

  if (!chat) {
    return (
      <div className="chat-page">
        <p className="chat-notice" role="status">
          {!error ? "Opening your chat…" : error.status === 404
            ? "This link is not valid or has expired. Please contact the pharmacy."
            : "We couldn't open the chat. Please try again in a moment."}
        </p>
      </div>
    );
  }

  const joined = chat.messages.some((m) => m.from === "staff");
  const firstReply = !chat.messages.some((m) => m.from === "customer");

  return (
    <div className="chat-page">
      <section className="chat-card" aria-label="Delivery check chat">
        <header className="chat-header">
          <span className="chat-mark" aria-hidden="true"><Icon name="plus" size={20} /></span>
          <div>
            <h1>{chat.pharmacy}</h1>
            <p><span className="online" aria-hidden="true" />{joined ? "Our team has joined" : "Automated assistant"}</p>
          </div>
          <ThemeToggle />
        </header>

        <div className="chat-messages" ref={list} aria-live="polite">
          <div className="order-card">
            <div>
              <strong>Order {chat.order_reference}</strong>
              <span className="delivered"><Icon name="check" size={12} /> Delivered</span>
            </div>
            <ul>
              {chat.items.map((item, i) => <li key={i}>{item.name}<span>× {item.quantity}</span></li>)}
            </ul>
            {chat.delivered_at && <small>{when(chat.delivered_at)}</small>}
          </div>
          {chat.messages.map((m, i) => (
            <div key={i} className={`row ${m.from}`}>
              {m.from === "assistant" && <Avatar />}
              {m.from === "staff" && <span className="avatar team" aria-hidden="true"><Icon name="people" size={14} /></span>}
              <div>
                {m.from === "staff" && <small className="sender">Pharmacy team</small>}
                <div className={`bubble ${m.from === "staff" ? "assistant" : m.from}`}>{m.text}</div>
                <time>{time(m.at)}</time>
              </div>
            </div>
          ))}
          {pending && <div className="row customer"><div><div className="bubble customer">{pending}</div></div></div>}
          {pending && !joined && (
            <div className="row assistant">
              <Avatar />
              <div className="bubble assistant typing" aria-label="Replying"><i /><i /><i /></div>
            </div>
          )}
        </div>

        {firstReply && !pending && (
          <div className="chat-suggestions">
            {SUGGESTIONS.map(([icon, label]) => (
              <button key={label} type="button" onClick={() => send(label)}>
                <Icon name={icon} size={16} /> {label}
              </button>
            ))}
          </div>
        )}

        {error && <p className="chat-error" role="alert">{error.message || "Not sent. Please try again."}</p>}

        <form className="chat-form" onSubmit={(e) => { e.preventDefault(); send(text); }}>
          <input ref={input} value={text} maxLength={500} aria-label="Your message"
            placeholder="Type your message" onChange={(e) => setText(e.target.value)} />
          <button type="submit" aria-label="Send" disabled={!text.trim() || !!pending}><Icon name="send" /></button>
        </form>
        <p className="chat-footnote">No medical advice is given here. In an emergency call 1990.</p>
      </section>
    </div>
  );
}
