"""Stage 1: FAQ answering via grounded LLM responses."""

from __future__ import annotations

import json
import os
from typing import Any

from openai import OpenAI

from src.models import AIResponse, ConversationState
from src.prompts import RESPONSE_JSON_SCHEMA, build_system_prompt


class FAQStage:
    """Handles SOP-grounded FAQ responses using structured LLM output."""

    CONFIDENCE_THRESHOLD = 0.5
    UNANSWERED_ESCALATION_LIMIT = 2

    def __init__(self, sop: dict[str, Any], mock_mode: bool = False) -> None:
        self.sop = sop
        self.mock_mode = mock_mode
        self.system_prompt = build_system_prompt(sop)
        self._client: OpenAI | None = None
        if not mock_mode:
            self._client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

    @property
    def model(self) -> str:
        return os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

    def process(self, state: ConversationState, user_message: str) -> AIResponse:
        if self.mock_mode:
            return self._mock_response(state, user_message)

        assert self._client is not None
        messages = [
            {"role": "system", "content": self.system_prompt},
            *state.conversation_history(),
            {"role": "user", "content": user_message},
        ]

        response = self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            response_format=RESPONSE_JSON_SCHEMA,
            temperature=0.2,
        )

        raw = response.choices[0].message.content or "{}"
        data = json.loads(raw)
        return self._parse_response(data)

    def _parse_response(self, data: dict[str, Any]) -> AIResponse:
        return AIResponse(
            reply=data["reply"],
            confidence=float(data["confidence"]),
            should_escalate=bool(data["should_escalate"]),
            escalation_reason=data.get("escalation_reason"),
            sop_gap=bool(data["sop_gap"]),
            detected_intent=data["detected_intent"],
        )

    def _mock_response(self, state: ConversationState, user_message: str) -> AIResponse:
        """Deterministic mock responses for offline testing and demos."""
        lower = user_message.lower()

        # Acknowledge lead qualification answers (captured before this call)
        if user_message.strip() in state.lead_answers.values():
            return AIResponse(
                reply="Thank you for sharing that — I've noted your details.",
                confidence=0.85,
                should_escalate=False,
                escalation_reason=None,
                sop_gap=False,
                detected_intent="lead_qualification",
            )

        if "botox" in lower and "price" in lower:
            return AIResponse(
                reply=(
                    "Botox treatments at Bloom Aesthetics Clinic start from £200, "
                    "depending on the treatment area. Would you like to book a free consultation?"
                ),
                confidence=0.95,
                should_escalate=False,
                escalation_reason=None,
                sop_gap=False,
                detected_intent="pricing_inquiry",
            )

        if "parking" in lower or "insurance" in lower:
            return AIResponse(
                reply=(
                    "I don't have information about that in our records. "
                    "Let me connect you with a team member who can help."
                ),
                confidence=0.2,
                should_escalate=True,
                escalation_reason="out_of_scope",
                sop_gap=True,
                detected_intent="out_of_scope_inquiry",
            )

        if any(w in lower for w in ("terrible", "awful", "complaint", "unacceptable", "angry")):
            return AIResponse(
                reply=(
                    "I'm sorry to hear you've had a frustrating experience. "
                    "I'm connecting you with a member of our team who can assist you directly."
                ),
                confidence=0.9,
                should_escalate=True,
                escalation_reason="complaint",
                sop_gap=False,
                detected_intent="complaint",
            )

        if "human" in lower or "speak to someone" in lower or "real person" in lower:
            return AIResponse(
                reply="Of course — I'll connect you with a team member right away.",
                confidence=1.0,
                should_escalate=True,
                escalation_reason="explicit_escalation",
                sop_gap=False,
                detected_intent="explicit_escalation",
            )

        if "book" in lower or "hour" in lower or "consultation" in lower or "filler" in lower:
            return AIResponse(
                reply=(
                    "We're open Monday–Saturday, 9 am–7 pm. "
                    "You can book via WhatsApp or our website, with 24-hour cancellation required. "
                    "Fillers start from £250 and consultations are free."
                ),
                confidence=0.92,
                should_escalate=False,
                escalation_reason=None,
                sop_gap=False,
                detected_intent="booking_inquiry",
            )

        return AIResponse(
            reply=(
                "Thank you for your message. How can I help you with our services or booking today?"
            ),
            confidence=0.7,
            should_escalate=False,
            escalation_reason=None,
            sop_gap=False,
            detected_intent="general_inquiry",
        )
