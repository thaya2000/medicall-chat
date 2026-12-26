"""Conversation records. Each chat is stored as one call log, so reports and the queue work unchanged."""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.models.call_log import CallLog
from app.schemas.call_schema import CallLogResponse
from app.utils.response import not_found

router = APIRouter(prefix="/calls", tags=["Conversations"])


@router.get("", response_model=list[CallLogResponse])
def list_calls(db: Session = Depends(get_db)):
    """List all call logs, most recent first."""
    return db.query(CallLog).order_by(CallLog.created_at.desc()).all()


@router.get("/{call_id}", response_model=CallLogResponse)
def get_call(call_id: uuid.UUID, db: Session = Depends(get_db)):
    """Fetch a single call log by id."""
    call_log = db.query(CallLog).filter(CallLog.id == call_id).first()
    if not call_log:
        raise not_found("Call log", call_id)
    return call_log
