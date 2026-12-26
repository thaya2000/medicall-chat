"""Chat routes. `/chat/links` is for staff and n8n; `/chat/t/{token}` is the customer's own link."""

import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import get_settings
from app.dependencies import get_db
from app.services import chat_service, order_service

router = APIRouter(prefix="/chat", tags=["Chat"])
settings = get_settings()


class Message(BaseModel):
    text: str = Field(..., min_length=1, max_length=500)


def _view(chat) -> dict:
    # Only what the customer needs: no phone, email, ids or staff notes.
    return {"pharmacy": settings.pharmacy_name, "order_reference": chat.order.order_reference,
            "delivered_at": chat.order.delivery_date,
            "items": [{"name": i.medicine_name, "quantity": i.quantity} for i in chat.order.items],
            "messages": chat.messages}


@router.post("/links/{order_id}")
def create_link(order_id: uuid.UUID, db: Session = Depends(get_db)):
    order = order_service.get_order(db, order_id)
    chat = chat_service.get_or_create_link(db, order)
    return {"url": f"{settings.frontend_url}/chat/{chat.token}", "expires_at": chat.expires_at,
            "order_reference": order.order_reference, "customer_name": order.customer.full_name,
            "email": order.customer.email}


@router.get("/t/{token}")
def read_chat(token: str, db: Session = Depends(get_db)):
    return _view(chat_service.get_chat(db, token))


@router.post("/t/{token}/messages")
def send_message(token: str, message: Message, db: Session = Depends(get_db)):
    chat = chat_service.get_chat(db, token)
    text = message.text.strip()
    if text:
        chat_service.handle_message(db, chat, text)
    return _view(chat)
