"""
Turns one customer message into a structured result.

A language model is used when a key is configured (OpenAI, else Gemini); otherwise, or if the
model fails, keyword rules are used. Whatever produced the result, the medical safety check runs
last, so a health concern never depends on a model or on the other rules getting it right.
"""

import json
import logging
import re

import httpx

from app.config import get_settings
from app.prompts.analysis_prompt import ANALYSIS_SYSTEM_PROMPT, REPLY_SYSTEM_PROMPT, build_user_prompt
from app.schemas.analysis_schema import AIAnalysisResult
from app.services.rag_service import get_policy_context_text
from app.utils.constants import (
    ANGRY_KEYWORDS,
    CONFIDENCE_HANDOFF_THRESHOLD,
    DAMAGED_PATTERNS,
    MEDICAL_PATTERNS,
    MISSING_ITEM_PATTERNS,
    NEGATED_PROBLEM_PATTERN,
    NO_ISSUE_PATTERNS,
    NOT_RECEIVED_PATTERNS,
    REFUND_PATTERNS,
    WRONG_MEDICINE_PATTERNS,
)

logger = logging.getLogger("medicall.ai_analysis_service")
settings = get_settings()


def _clean(text: str) -> str:
    return text.lower().replace("\u2019", "'")


def _matches(patterns: tuple[str, ...], text: str) -> bool:
    return any(re.search(rf"\b(?:{pattern})", text) for pattern in patterns)


def is_medical(text: str) -> bool:
    return _matches(MEDICAL_PATTERNS, _clean(text))


def analyze_transcript(transcript: str) -> AIAnalysisResult:
    result = None
    if settings.llm_enabled or settings.gemini_enabled:
        try:
            prompt = build_user_prompt(transcript, _policy_context(transcript))
            raw = _ask_openai(prompt) if settings.llm_enabled else _ask_gemini(prompt)
            result = AIAnalysisResult(**json.loads(raw[raw.index("{") : raw.rindex("}") + 1]))
        except Exception:  # noqa: BLE001 - any model problem falls back to the rules
            logger.exception("Model analysis failed - using the keyword rules instead.")
    return _apply_safety_overrides(transcript, result or _analyze_with_rules(transcript))


# A written reply containing any of these is thrown away and the fixed text is sent instead.
UNSAFE_REPLY = re.compile(
    r"\b(dos(e|age)|take (it|them|one|two|your)|you (can|may|should) (take|use|stop)|side effect|"
    r"refunded|we('ll| will) (refund|replace|send)|guarantee)|https?://", re.I
)


def write_reply(messages: list[dict], order: str, fallback: str) -> str:
    """Let the model word the answer. Any failure or doubtful wording keeps the fixed text."""
    if not (settings.llm_enabled or settings.gemini_enabled):
        return fallback
    talk = "\n".join(f"{m['from']}: {m['text']}" for m in messages[-8:])
    prompt = (f"ORDER: {order}\n\nPHARMACY POLICY EXCERPTS:\n{_policy_context(messages[-1]['text']) or 'None.'}"
              f"\n\nCONVERSATION:\n{talk}")
    try:
        ask = _ask_openai if settings.llm_enabled else _ask_gemini
        reply = ask(prompt, REPLY_SYSTEM_PROMPT, as_json=False).strip()
    except Exception:  # noqa: BLE001 - the chat must answer even when the model does not
        logger.exception("Model reply failed - sending the fixed reply.")
        return fallback
    return reply if reply and len(reply) <= 500 and not UNSAFE_REPLY.search(reply) else fallback


def _policy_context(transcript: str) -> str:
    try:
        return get_policy_context_text(transcript, top_k=3)
    except Exception:  # noqa: BLE001 - policy search is a helpful extra, not a requirement
        logger.exception("Policy search failed - continuing without it.")
        return ""


def _ask_openai(prompt: str, system: str = ANALYSIS_SYSTEM_PROMPT, as_json: bool = True) -> str:
    from openai import OpenAI

    client = OpenAI(api_key=settings.openai_api_key, timeout=15)
    response = client.chat.completions.create(
        model=settings.openai_chat_model,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        **({"response_format": {"type": "json_object"}} if as_json else {}),
        temperature=0.2,
    )
    return response.choices[0].message.content


def _ask_gemini(prompt: str, system: str = ANALYSIS_SYSTEM_PROMPT, as_json: bool = True) -> str:
    response = httpx.post(
        "https://generativelanguage.googleapis.com/v1beta/interactions",
        headers={"x-goog-api-key": settings.gemini_api_key, "Api-Revision": "2026-05-20"},
        json={
            "model": settings.gemini_model,
            "system_instruction": system,
            "input": prompt,
            **({"response_format": {
                "type": "text",
                "mime_type": "application/json",
                "schema": AIAnalysisResult.model_json_schema(),
            }} if as_json else {}),
            "store": False,
        },
        timeout=15,
    )
    response.raise_for_status()
    step = next(s for s in response.json()["steps"] if s["type"] == "model_output")
    return next(c["text"] for c in step["content"] if c["type"] == "text")


def _analyze_with_rules(transcript: str) -> AIAnalysisResult:
    text = _clean(transcript)
    # "nothing is missing" / "not damaged" report the absence of a problem.
    text, negated = re.subn(NEGATED_PROBLEM_PATTERN, " ", text)
    not_received = _matches(NOT_RECEIVED_PATTERNS, text)

    # (matched, issue_type, priority, pharmacist, confidence, summary) - most serious first
    rules = (
        (_matches(MEDICAL_PATTERNS, text), "pharmacist_support", "critical", True, 0.8,
         "Customer raised a health or medicine-use concern."),
        (_matches(WRONG_MEDICINE_PATTERNS, text), "wrong_medicine", "critical", True, 0.82,
         "Customer reports receiving the wrong medicine."),
        (_matches(DAMAGED_PATTERNS, text), "damaged_package", "high", False, 0.8,
         "Customer reports damaged or tampered packaging."),
        (not_received, "missing_item", "high", False, 0.85, "Customer says the order did not arrive."),
        (_matches(MISSING_ITEM_PATTERNS, text), "missing_item", "high", False, 0.85,
         "Customer reports missing items."),
        (_matches(REFUND_PATTERNS, text), "refund_or_replacement", "medium", False, 0.75,
         "Customer asked for a refund or replacement."),
        (negated > 0 or _matches(NO_ISSUE_PATTERNS, text), "no_issue", "low", False, 0.9,
         "Customer confirmed the delivery with no problems."),
    )
    _, issue_type, priority, pharmacist, confidence, summary = next(
        (rule for rule in rules if rule[0]),
        (True, "other", "medium", False, 0.5, "Customer's message did not match a known category."),
    )

    handoff = issue_type != "no_issue"
    sentiment = {"no_issue": "positive", "other": "neutral"}.get(issue_type, "concerned")
    if _matches(ANGRY_KEYWORDS, text):
        sentiment, handoff = "angry", True
        priority = "critical" if priority == "critical" else "high"

    return AIAnalysisResult(
        delivery_confirmed=not not_received,
        issue_type=issue_type,
        sentiment=sentiment,
        priority=priority,
        handoff_required=handoff,
        pharmacist_required=pharmacist,
        confidence_score=confidence,
        summary=summary,
    )


def _apply_safety_overrides(transcript: str, result: AIAnalysisResult) -> AIAnalysisResult:
    data = result.model_dump()
    if is_medical(transcript):
        data.update(pharmacist_required=True, handoff_required=True, priority="critical")
        if data["issue_type"] != "wrong_medicine":
            data["issue_type"] = "pharmacist_support"
    if data["pharmacist_required"] or data["confidence_score"] < CONFIDENCE_HANDOFF_THRESHOLD:
        data["handoff_required"] = True
    return AIAnalysisResult(**data)
