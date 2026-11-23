"""Check a message and apply the Unsure rules (decisions 034, 041, 043, 047)."""
from dataclasses import dataclass, replace

from app.explainer import explain
from app.preprocessor import clean_text
from app.signals import find_signs

# Kept at 0.7 after Stage 11 (decision 041) and Stage 12b (decision 047).
UNSURE_THRESHOLD = 0.7


@dataclass(frozen=True)
class CheckResult:
    label: str
    confidence: float | None
    status: str
    reasons: list


class CheckService:
    """Runs a check with whichever classifier it's given (real or mock)."""

    def __init__(self, classifier, threshold=UNSURE_THRESHOLD):
        self._classifier = classifier
        self._threshold = threshold

    def check(self, message):
        """Return a CheckResult for one message. Nothing is stored or logged."""
        cleaned = clean_text(message)
        prediction = self._classifier.classify(cleaned)

        # Checked first: with no evidence, the model's answer just reflects how common each class is.
        if prediction.recognised_terms == 0:
            return CheckResult(label="unsure", confidence=None, status="no_recognised_terms", reasons=[])

        # Only the three result-changing signs (decision 041) can rule out Looks legitimate.
        if prediction.label == "ham" and any(s.changes_result for s in find_signs(cleaned)):
            # No confidence is shown: a high ham probability next to Unsure would read as reassurance.
            return CheckResult(
                label="unsure", confidence=None, status="warning_signs",
                reasons=_signs_only(explain(cleaned, prediction)),
            )

        label, confidence = self._decide(prediction.probabilities)
        if label is None:
            top = prediction.probabilities[prediction.label]
            return CheckResult(
                label="unsure", confidence=top, status="low_confidence",
                reasons=_signs_only(explain(cleaned, prediction)),
            )

        # Reasons are for the label actually shown, which can differ from the model's top label.
        reasons = explain(cleaned, replace(prediction, label=label))
        return CheckResult(label=label, confidence=confidence, status="rated", reasons=reasons)

    def _decide(self, probabilities):
        """Return (label, confidence), or (None, None) for Unsure (decision 047).

        "Genuine or unwanted?" is asked first. When it's clearly unwanted but not clearly
        marketing, Likely scam is shown: the safer of the two warnings.
        """
        ham, spam, scam = probabilities["ham"], probabilities["spam"], probabilities["smishing"]
        if ham >= self._threshold:
            return "ham", ham
        if spam >= self._threshold:
            return "spam", spam
        if spam + scam >= self._threshold:
            return "smishing", spam + scam
        return None, None


def _signs_only(reasons):
    """Next to Unsure, only real signs are shown: a fallback such as "No common warning signs
    found" would contradict the result."""
    return [reason for reason in reasons if reason.term is not None]
