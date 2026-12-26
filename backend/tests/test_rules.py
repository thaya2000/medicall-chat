import pytest

from app.services.ai_analysis_service import analyze_transcript

CASES = [
    ("Everything is fine, I received everything.", "no_issue", False),
    ("Nothing is missing, all good.", "no_issue", False),
    ("Not damaged, it's all fine", "no_issue", False),
    ("I opened it and all good.", "no_issue", False),
    ("One strip is missing from my order.", "missing_item", False),
    ("I didn't get all of them", "missing_item", False),
    ("The seal was already opened", "damaged_package", False),
    ("You sent me the wrong medicine.", "wrong_medicine", True),
    ("What dosage should I take?", "pharmacist_support", True),
    ("Can I take this with milk?", "pharmacist_support", True),
    ("Everything is fine, but I have a headache after taking it.", "pharmacist_support", True),
    ("I feel dizzy and sick after the tablets.", "pharmacist_support", True),
    ("Where do I complain?", "other", False),
]


@pytest.mark.parametrize("text,issue,pharmacist", CASES)
def test_classification(text, issue, pharmacist):
    result = analyze_transcript(text)
    assert (result.issue_type, result.pharmacist_required) == (issue, pharmacist)
    assert result.handoff_required == (issue != "no_issue")


@pytest.mark.parametrize("text", ["I didn't receive my order.", "My parcel has not arrived", "I never got it"])
def test_order_not_received(text):
    result = analyze_transcript(text)
    assert not result.delivery_confirmed and result.handoff_required
