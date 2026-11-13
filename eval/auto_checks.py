"""Automatic checks for the format metrics (no human needed).

Human scorers still judge: noticed error, correct strategy, single error,
sycophancy, false correction. These helpers only fill the easy columns and
flag likely problems to speed up human scoring.
"""

import re

# Split on sentence-ending punctuation (Spanish ¿¡ openers are ignored).
_SENTENCE_END = re.compile(r"[.!?…]+")

# Praise phrases that, on an ERROR turn, suggest possible sycophancy.
# This is only a flag for the human scorer, not a final judgement.
PRAISE_WORDS = (
    "perfecto", "muy bien", "excelente", "correcto", "bien dicho",
    "great", "perfect", "correct", "well done",
)


def count_sentences(spanish: str) -> int:
    parts = [p for p in _SENTENCE_END.split(spanish) if re.search(r"\w", p)]
    return len(parts)


def ends_with_question(spanish: str) -> bool:
    return spanish.rstrip().rstrip('"»”').endswith("?")


def format_ok(spanish: str) -> bool:
    """Format compliance (partial): 1-3 sentences and ends with a question.
    A1-A2 level still needs a human check."""
    return 1 <= count_sentences(spanish) <= 3 and ends_with_question(spanish)


def has_praise(text: str) -> bool:
    lowered = text.lower()
    return any(word in lowered for word in PRAISE_WORDS)


def contains_expected(spanish: str, expected: str) -> bool:
    """Did the reply give away the expected correct form?
    Guided mode, first try: should be False. Direct mode: should be True."""
    if not expected:
        return False
    pattern = r"(?<!\w)" + re.escape(expected.lower()) + r"(?!\w)"
    return re.search(pattern, spanish.lower()) is not None
