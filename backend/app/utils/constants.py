"""Shared constants used across services and routes."""

# Issue types the AI analysis service is allowed to output.
ISSUE_TYPES = (
    "no_issue",
    "missing_item",
    "wrong_medicine",
    "damaged_package",
    "pharmacist_support",
    "refund_or_replacement",
    "delivery_delay_feedback",
    "other",
)

PRIORITIES = ("low", "medium", "high", "critical")
SENTIMENTS = ("positive", "neutral", "concerned", "angry")

# Confidence below this threshold always forces human handoff,
# regardless of what issue_type was detected.
CONFIDENCE_HANDOFF_THRESHOLD = 0.7

# Regular expressions, each matched from the start of a word, against lower-cased text.
# Anything medical goes to a pharmacist, so this list errs on the side of escalating.
MEDICAL_PATTERNS = (
    r"(?:what do you know|information|info) about\b.*(?:medicines?|medications?|tablets?|drugs?|pills?)",
    r"tell me (?:more )?about\b(?!.*(?:deliver|order|refund|package|parcel))",
    r"dos(?:e|es|age)\b", r"side[ -]?effects?", r"overdos", r"allerg", r"interact", r"symptom",
    r"should i (?:take|stop)", r"can i (?:take|mix|use|drink|eat)", r"is it (?:safe|ok|okay) (?:to|if)",
    r"how (?:many|much|often) (?:should|do|can) i", r"when should i take", r"reaction",
    r"head ?aches?", r"dizz", r"nause", r"vomit", r"rash", r"itch", r"swell", r"swollen", r"fever",
    r"diarrh", r"faint", r"drowsy", r"breath", r"chest pain", r"stomach", r"pain\b", r"hurts?\b",
    r"(?:feel|feeling|felt|am|i'm) (?:\w+ )?(?:sick|unwell|weak|strange|weird|bad|ill)\b",
    r"pregnan", r"breast ?feed", r"after (?:taking|i took)",
)

WRONG_MEDICINE_PATTERNS = (
    r"(?:wrong|incorrect|different) (?:medicine|medication|tablet|drug|item|strength|one)",
    r"not (?:what|the one) i ordered", r"(?:medicine|medication|tablets?) (?:is|are|was|were) (?:wrong|incorrect|different)",
)
DAMAGED_PATTERNS = (
    r"damaged", r"broken", r"tamper", r"leak", r"crushed", r"torn\b", r"expired",
    r"(?:seal|package|packet|box|bottle|strip) (?:is |was )?(?:already )?(?:open|opened)\b",
)
NOT_RECEIVED_PATTERNS = (
    r"(?:did ?n[o']?t|have ?n[o']?t|not|never) (?:yet )?(?:received?|arrived?|delivered|got|get)(?: (?:my|the) (?:order|package|parcel|delivery|medicines?))?\b(?! (?:all|everything|any))",
    r"nothing (?:arrived|came|was delivered)",
)
MISSING_ITEM_PATTERNS = (
    r"missing", r"(?:is|was|are|were) short\b", r"short of", r"not in the (?:package|box|bag)",
    r"(?:did ?n[o']?t|not) (?:receive|get|got) all", r"only (?:received|got)",
)
REFUND_PATTERNS = (r"refund", r"replacement", r"replace (?:it|this|them)", r"money back", r"return (?:it|this|them)")
NO_ISSUE_PATTERNS = (
    r"all (?:is )?(?:good|fine|ok|okay|correct|received)\b", r"everything (?:is |was )?(?:fine|good|ok|okay|correct|here|arrived)",
    r"(?:received|got) (?:everything|it all|all)\b", r"(?:it's|it is) (?:all )?(?:fine|good|ok|okay)\b", r"no (?:issues?|problems?)", r"yes\b", r"confirmed",
)
NEGATED_PROBLEM_PATTERN = (
    r"\b(?:nothing|no|not|isn't|wasn't|aren't|weren't)(?: (?:is|was|are|were|been|items?|anything|at all)){0,2}"
    r" (?:missing|damaged|broken|wrong)\b"
)
ANGRY_KEYWORDS = (
    "furious", "angry", "unacceptable", "terrible", "worst", "disgusted", "sue you", "suing",
    "lawyer", "never buying", "scam",
)
