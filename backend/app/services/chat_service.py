"""
The customer chat.

A model (or the keyword rules) sorts what the customer writes. With a model key, the model also
words the reply. Health and wrong-medicine cases always get the fixed text below, as does any
message when there is no model or its wording is doubtful. Once a staff member has written in a chat,
the assistant stops answering, except to give the safety text for a health message.
"""

import re
import secrets
from datetime import timedelta

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.ai_call_analysis import AICallAnalysis
from app.models.call_log import CallLog, CallStatus
from app.models.chat_session import CaseResolution, ChatSession, HandoffNotice
from app.models.medicine_order import DeliveryStatus, MedicineOrder, OrderCallStatus
from app.schemas.analysis_schema import AIAnalysisResult
from app.services.ai_analysis_service import analyze_transcript, is_medical, write_reply
from app.utils.response import bad_request, not_found
from app.utils.timezone import now_sl

settings = get_settings()

MAX_CUSTOMER_MESSAGES = 30
SEVERITY = ["no_issue", "delivery_delay_feedback", "other", "refund_or_replacement",
            "missing_item", "damaged_package", "pharmacist_support", "wrong_medicine"]
PRIORITIES = ["low", "medium", "high", "critical"]

GREETING_ONLY = re.compile(r"^\s*(hi|hii+|hello|hey|good (morning|afternoon|evening))[\s!.,]*$", re.I)
HAS_QUESTION = re.compile(r"^\s*i (have|'ve got) a question[\s!.,]*$", re.I)
NOTHING_MORE = re.compile(r"^\s*(no|nope|no thanks?( you)?|that'?s (all|it)|nothing( else)?|thanks?( you)?|ok(ay)?)[\s!.,]*$", re.I)

EMERGENCY = ("If you feel seriously unwell, for example trouble breathing, swelling or severe pain, "
             "call 1990 or go to the nearest hospital now.")
REPLIES = {
    "pharmacist_support": "I can't give medical advice, so I've asked a pharmacist to contact you. "
                          f"{EMERGENCY} Is there anything else about your delivery?",
    "wrong_medicine": "I'm sorry about that. Please don't take the medicine you're unsure about. "
                      "A pharmacist will contact you. Is there anything else?",
    "damaged_package": "I'm sorry. Please don't use anything that is damaged until our team has checked it. "
                       "They will contact you. Is there anything else?",
    "missing_item": "I'm sorry about that. I've told our team and they will contact you. "
                    "Is there anything else you'd like to add?",
    "refund_or_replacement": "I've passed your request to our team, and they will contact you. "
                             "Is there anything else?",
    "delivery_delay_feedback": "Sorry for the wait, and thank you for telling us. Is there anything else?",
    "no_issue": "Thank you for confirming. We're glad everything arrived. Take care.",
}
UNCLEAR = ("Sorry, I didn't quite understand. Our team will read your message. "
           "Did everything arrive, complete and undamaged?")
DONE = "Thank you. Our team has your message and will follow up if needed. Take care."


def greeting(order: MedicineOrder) -> str:
    items = ", ".join(f"{i.medicine_name} × {i.quantity}" for i in order.items) or "your medicines"
    first = order.customer.full_name.split()[0]
    return (f"Hello {first}, this is the automated assistant of {settings.pharmacy_name}. "
            f"Your order {order.order_reference} ({items}) is marked as delivered. "
            "Did everything arrive correctly?")


def get_or_create_link(db: Session, order: MedicineOrder) -> ChatSession:
    if order.delivery_status != DeliveryStatus.DELIVERED.value:
        raise bad_request("A chat link can only be made for a delivered order.")
    chat = (db.query(ChatSession)
            .filter(ChatSession.order_id == order.id, ChatSession.expires_at > now_sl())
            .first())
    if chat is None:
        chat = ChatSession(
            token=secrets.token_urlsafe(24),
            order_id=order.id,
            messages=[{"from": "assistant", "text": greeting(order), "at": now_sl().isoformat()}],
            expires_at=now_sl() + timedelta(days=settings.chat_link_days),
        )
        db.add(chat)
    if order.call_status in (OrderCallStatus.PENDING.value, OrderCallStatus.FAILED.value):
        order.call_status = OrderCallStatus.TRIGGERED.value
    db.commit()
    db.refresh(chat)
    return chat


def get_chat(db: Session, token: str) -> ChatSession:
    chat = db.query(ChatSession).filter(ChatSession.token == token).first()
    if chat is None or chat.expires_at <= now_sl():
        raise not_found("Chat", "this link")
    return chat


def handle_message(db: Session, chat: ChatSession, text: str) -> None:
    said = [m["text"] for m in chat.messages if m["from"] == "customer"]
    if len(said) >= MAX_CUSTOMER_MESSAGES and not is_medical(text):
        raise bad_request("This chat is full. Please phone the pharmacy.")

    joined = any(m["from"] == "staff" for m in chat.messages)
    if not joined and GREETING_ONLY.match(text):
        reply = "Hello. Did your order arrive complete and undamaged?"
    elif not joined and HAS_QUESTION.match(text):
        reply = "Of course. What would you like to ask?"
    elif chat.call_log_id and NOTHING_MORE.match(text):
        reply = None if joined else DONE
    else:
        result = analyze_transcript(text)
        reply = REPLIES.get(result.issue_type, UNCLEAR)
        if joined:
            if not is_medical(text):
                reply = None
        elif not (result.pharmacist_required or is_medical(text)):
            items = ", ".join(f"{i.medicine_name} × {i.quantity}" for i in chat.order.items)
            reply = write_reply(chat.messages + [{"from": "customer", "text": text}],
                                f"{chat.order.order_reference}: {items}", reply)
            # The chat may only say a pharmacist is involved when the case really goes to one.
            if "pharmacist" in reply.lower():
                result = result.model_copy(update={
                    "issue_type": "pharmacist_support", "priority": "critical",
                    "pharmacist_required": True, "handoff_required": True,
                    "summary": "Customer asked something for a pharmacist.",
                })
                reply = REPLIES["pharmacist_support"]
        _record(db, chat, result, said + [text])

    new = [("customer", text)] + ([("assistant", reply)] if reply else [])
    _append(db, chat, new)


SPEAKERS = {"customer": "Customer", "assistant": "Assistant", "staff": "Staff"}


def _append(db: Session, chat: ChatSession, new: list[tuple[str, str]]) -> None:
    db.flush()
    db.refresh(chat, ["messages"])  # keep anything the other side wrote while we were working
    now = now_sl().isoformat()
    chat.messages = chat.messages + [{"from": who, "text": text, "at": now} for who, text in new]
    if chat.call_log_id:
        db.get(CallLog, chat.call_log_id).transcript = "\n".join(
            f"{SPEAKERS[m['from']]}: {m['text']}" for m in chat.messages
        )
    db.commit()


def chat_for_case(db: Session, analysis_id) -> ChatSession:
    row = db.get(AICallAnalysis, analysis_id)
    chat = row and db.query(ChatSession).filter(ChatSession.call_log_id == row.call_log_id).first()
    if not chat:
        raise not_found("Chat for case", analysis_id)
    return chat


def staff_reply(db: Session, chat: ChatSession, text: str) -> None:
    if chat.expires_at <= now_sl():
        raise bad_request("The customer's chat link has expired. Please phone them.")
    _append(db, chat, [("staff", text)])


def _record(db: Session, chat: ChatSession, new: AIAnalysisResult, said: list[str]) -> None:
    """Keep one analysis per chat that only ever gets more serious."""
    order = chat.order
    call = db.get(CallLog, chat.call_log_id) if chat.call_log_id else None
    if call is None:
        call = CallLog(order_id=order.id, customer_id=order.customer_id,
                       call_status=CallStatus.COMPLETED.value, call_started_at=now_sl())
        db.add(call)
        db.flush()
        chat.call_log_id = call.id
    call.call_ended_at = now_sl()

    row = db.query(AICallAnalysis).filter(AICallAnalysis.call_log_id == call.id).first()
    quote = f' Customer wrote: "{said[-1]}"'
    if row is None:
        row = AICallAnalysis(call_log_id=call.id, ai_summary=new.summary + quote,
                             **new.model_dump(exclude={"summary"}))
        db.add(row)
    else:
        worse_type = SEVERITY.index(new.issue_type) > SEVERITY.index(row.issue_type)
        worse = (worse_type or PRIORITIES.index(new.priority) > PRIORITIES.index(row.priority)
                 or (new.pharmacist_required and not row.pharmacist_required))
        if worse_type:
            row.issue_type, row.confidence_score = new.issue_type, new.confidence_score
        if new.sentiment == "angry" or (worse and row.sentiment != "angry"):
            row.sentiment = new.sentiment
        row.priority = max(row.priority, new.priority, key=PRIORITIES.index)
        row.delivery_confirmed = row.delivery_confirmed and new.delivery_confirmed
        row.handoff_required = row.handoff_required or new.handoff_required
        row.pharmacist_required = row.pharmacist_required or new.pharmacist_required
        if new.issue_type != "no_issue":
            row.ai_summary += f" | {new.summary}{quote}"
        db.flush()
        reopened = 0
        if new.issue_type != "no_issue":  # a new problem puts a resolved case back in the queue
            reopened = db.query(CaseResolution).filter(CaseResolution.analysis_id == row.id).delete()
        if worse or reopened:  # alert staff again
            db.query(HandoffNotice).filter(HandoffNotice.analysis_id == row.id).delete()

    order.call_status = (OrderCallStatus.HANDOFF_REQUIRED if row.handoff_required
                         else OrderCallStatus.COMPLETED).value
