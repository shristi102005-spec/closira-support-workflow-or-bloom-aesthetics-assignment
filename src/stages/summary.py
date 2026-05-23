"""Stage 4: End-of-session structured summary generation."""

from __future__ import annotations

import json
import os
from typing import Any

from openai import OpenAI

from src.models import ConversationState, SessionSummary
from src.prompts import SUMMARY_JSON_SCHEMA, build_system_prompt
from src.stages.lead_qualification import LeadQualificationStage


class SummaryStage:
    """Generates a structured conversation summary at session end."""

    def __init__(
        self,
        sop: dict[str, Any],
        lead_stage: LeadQualificationStage,
        mock_mode: bool = False,
    ) -> None:
        self.sop = sop
        self.lead_stage = lead_stage
        self.mock_mode = mock_mode
        self._client: OpenAI | None = None
        if not mock_mode:
            self._client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

    @property
    def model(self) -> str:
        return os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

    def generate(self, state: ConversationState) -> SessionSummary:
        if self.mock_mode:
            return self._mock_summary(state)

        assert self._client is not None
        transcript = "\n".join(
            f"{m.role.upper()}: {m.content}" for m in state.messages
        )
        prompt = f"""Based on this customer support conversation transcript, produce a structured session summary.

Transcript:
{transcript}

Lead qualification data collected:
{self.lead_stage.summary_text(state)}

SOP gaps logged during session: {state.sop_gaps}
Escalations: {[e.reason.value for e in state.escalations]}
"""

        response = self._client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": build_system_prompt(self.sop)},
                {"role": "user", "content": prompt},
            ],
            response_format=SUMMARY_JSON_SCHEMA,
            temperature=0.1,
        )

        raw = response.choices[0].message.content or "{}"
        data = json.loads(raw)
        return SessionSummary(
            customer_intent=data["customer_intent"],
            key_details=data["key_details"],
            sop_gaps=data["sop_gaps_identified"] or state.sop_gaps,
            escalations=[
                {"reason": e.reason.value, "detail": e.detail} for e in state.escalations
            ],
            recommended_next_action=data["recommended_next_action"],
            lead_qualification_summary=data["lead_qualification_summary"],
        )

    def _mock_summary(self, state: ConversationState) -> SessionSummary:
        intents = [
            m.content for m in state.messages if m.role == "user"
        ]
        return SessionSummary(
            customer_intent=state.customer_intent or (intents[0][:80] if intents else "General inquiry"),
            key_details={
                "services_discussed": ["Botox"] if any("botox" in i.lower() for i in intents) else [],
                "booking_interest": any("book" in i.lower() for i in intents),
                "other_notes": f"{len(state.messages)} messages exchanged",
            },
            sop_gaps=state.sop_gaps,
            escalations=[
                {"reason": e.reason.value, "detail": e.detail} for e in state.escalations
            ],
            recommended_next_action=(
                "Human follow-up required due to escalation."
                if state.is_escalated
                else "Send booking link and schedule free consultation."
            ),
            lead_qualification_summary=self.lead_stage.summary_text(state),
        )

    @staticmethod
    def format_summary(summary: SessionSummary) -> str:
        lines = [
            "=" * 60,
            "SESSION SUMMARY",
            "=" * 60,
            f"Customer intent: {summary.customer_intent}",
            "",
            "Key details:",
            f"  Services discussed: {', '.join(summary.key_details.get('services_discussed', [])) or 'None'}",
            f"  Booking interest: {summary.key_details.get('booking_interest', False)}",
            f"  Notes: {summary.key_details.get('other_notes', '')}",
            "",
            f"Lead qualification:\n{summary.lead_qualification_summary}",
            "",
            "SOP gaps identified:",
        ]
        if summary.sop_gaps:
            for gap in summary.sop_gaps:
                lines.append(f"  - {gap}")
        else:
            lines.append("  None")

        lines.extend(["", "Escalations:"])
        if summary.escalations:
            for esc in summary.escalations:
                lines.append(f"  - {esc['reason']}: {esc['detail']}")
        else:
            lines.append("  None")

        lines.extend(
            [
                "",
                f"Recommended next action: {summary.recommended_next_action}",
                "=" * 60,
            ]
        )
        return "\n".join(lines)
