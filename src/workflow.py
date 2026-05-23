"""Orchestrates the four-stage customer support workflow."""

from __future__ import annotations

import logging
import uuid
from typing import Any

from src.models import ConversationStage, ConversationState
from src.sop_loader import load_sop
from src.stages.escalation import EscalationStage
from src.stages.faq import FAQStage
from src.stages.lead_qualification import LeadQualificationStage
from src.stages.summary import SummaryStage

logger = logging.getLogger("support.workflow")


class SupportWorkflow:
    """End-to-end support conversation handler."""

    GREETING = (
        "Hello! Welcome to Bloom Aesthetics Clinic. "
        "I'm Closira, your virtual assistant. How can I help you today?"
    )

    def __init__(self, mock_mode: bool = False, sop_path: str | None = None) -> None:
        from pathlib import Path

        self.sop = load_sop(Path(sop_path) if sop_path else None)
        self.mock_mode = mock_mode

        self.faq = FAQStage(self.sop, mock_mode=mock_mode)
        self.lead = LeadQualificationStage(self.sop)
        self.escalation = EscalationStage(self.sop)
        self.summary = SummaryStage(self.sop, self.lead, mock_mode=mock_mode)

    def start_session(self) -> ConversationState:
        session_id = str(uuid.uuid4())[:8]
        state = ConversationState(session_id=session_id)
        state.add_message("assistant", self.GREETING)
        state.stage = ConversationStage.FAQ
        logger.info("Session started: %s", session_id)
        return state

    def handle_message(self, state: ConversationState, user_message: str) -> str:
        """Process one customer turn through FAQ → escalation → lead qual stages."""
        user_message = user_message.strip()
        if not user_message:
            return "Please enter a message."

        # Capture lead qual answer if we're waiting for one
        self.lead.try_capture_from_message(state, user_message)
        state.add_message("user", user_message)

        # Stage 1: FAQ (grounded LLM response)
        ai_response = self.faq.process(state, user_message)
        if ai_response.detected_intent:
            state.customer_intent = ai_response.detected_intent

        reply = ai_response.reply

        # Stage 3: Escalation detection
        event = self.escalation.evaluate(state, ai_response, user_message)
        if event:
            reply += self.escalation.escalation_reply_suffix()
            state.stage = ConversationStage.ESCALATED
        elif not state.is_escalated:
            # Stage 2: Lead qualification (inject next question when appropriate)
            reply = self.lead.inject_qualification_prompt(state, reply)

        state.add_message("assistant", reply)
        return reply

    def end_session(self, state: ConversationState) -> str:
        """Stage 4: Generate and return structured session summary."""
        state.stage = ConversationStage.SUMMARY
        summary = self.summary.generate(state)
        formatted = SummaryStage.format_summary(summary)
        logger.info("Session %s ended. Summary generated.", state.session_id)
        return formatted

    def run_scripted_turns(
        self, turns: list[str], end_after: bool = True
    ) -> tuple[ConversationState, list[str]]:
        """Run a scripted conversation (for tests and transcript generation)."""
        state = self.start_session()
        replies: list[str] = [self.GREETING]
        for turn in turns:
            reply = self.handle_message(state, turn)
            replies.append(reply)
        if end_after:
            replies.append(self.end_session(state))
        return state, replies
