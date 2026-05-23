"""Stage 3: Escalation detection and logging."""

from __future__ import annotations

import logging
from typing import Any

from src.models import AIResponse, ConversationState, EscalationEvent, EscalationReason
from src.stages.faq import FAQStage

logger = logging.getLogger("support.escalation")


REASON_MAP = {
    "low_confidence": EscalationReason.LOW_CONFIDENCE,
    "out_of_scope": EscalationReason.OUT_OF_SCOPE,
    "complaint": EscalationReason.COMPLAINT,
    "medical_question": EscalationReason.MEDICAL_QUESTION,
    "pricing_negotiation": EscalationReason.PRICING_NEGOTIATION,
    "angry_sentiment": EscalationReason.ANGRY_SENTIMENT,
    "explicit_escalation": EscalationReason.EXPLICIT_ESCALATION,
    "unanswered_threshold": EscalationReason.UNANSWERED_THRESHOLD,
}


class EscalationStage:
    """Evaluates AI output and conversation state for handoff triggers."""

    def __init__(self, sop: dict[str, Any]) -> None:
        self.sop = sop

    def evaluate(
        self,
        state: ConversationState,
        ai_response: AIResponse,
        user_message: str,
    ) -> EscalationEvent | None:
        reason_code = ai_response.escalation_reason
        should_escalate = ai_response.should_escalate

        # Track consecutive SOP gaps
        if ai_response.sop_gap:
            state.sop_gaps.append(user_message)
            state.unanswered_sop_count += 1
        else:
            state.unanswered_sop_count = 0

        # Threshold-based escalation per SOP rules
        if state.unanswered_sop_count > FAQStage.UNANSWERED_ESCALATION_LIMIT:
            should_escalate = True
            reason_code = "unanswered_threshold"

        # Low confidence fallback
        if ai_response.confidence < FAQStage.CONFIDENCE_THRESHOLD and not ai_response.sop_gap:
            should_escalate = True
            reason_code = reason_code or "low_confidence"

        if not should_escalate:
            return None

        reason = REASON_MAP.get(reason_code or "low_confidence", EscalationReason.LOW_CONFIDENCE)
        detail = self._build_detail(reason, ai_response, user_message)
        event = EscalationEvent(reason=reason, detail=detail)

        state.escalations.append(event)
        state.is_escalated = True

        logger.warning(
            "ESCALATION | session=%s reason=%s detail=%s",
            state.session_id,
            reason.value,
            detail,
        )
        return event

    def _build_detail(
        self,
        reason: EscalationReason,
        ai_response: AIResponse,
        user_message: str,
    ) -> str:
        snippets = {
            EscalationReason.LOW_CONFIDENCE: (
                f"Confidence {ai_response.confidence:.2f} below threshold "
                f"{FAQStage.CONFIDENCE_THRESHOLD}"
            ),
            EscalationReason.OUT_OF_SCOPE: f"Question not in SOP: {user_message[:120]}",
            EscalationReason.COMPLAINT: "Customer expressed a complaint or dissatisfaction",
            EscalationReason.MEDICAL_QUESTION: "Medical or health advice request detected",
            EscalationReason.PRICING_NEGOTIATION: "Pricing negotiation or discount request",
            EscalationReason.ANGRY_SENTIMENT: "Negative or frustrated sentiment detected",
            EscalationReason.EXPLICIT_ESCALATION: "Customer requested human agent",
            EscalationReason.UNANSWERED_THRESHOLD: (
                f"Exceeded {FAQStage.UNANSWERED_ESCALATION_LIMIT} unanswered SOP questions"
            ),
        }
        return snippets.get(reason, user_message[:120])

    def escalation_reply_suffix(self) -> str:
        contact = self.sop["contact"]
        return (
            f"\n\nA team member will follow up shortly. "
            f"You can also reach us on WhatsApp ({contact['whatsapp']}) "
            f"or email ({contact['email']})."
        )
