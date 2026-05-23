"""Stage 2: Lead qualification question management."""

from __future__ import annotations

from typing import Any

from src.models import ConversationState, ConversationStage


class LeadQualificationStage:
    """Tracks and prompts structured lead qualification questions."""

    def __init__(self, sop: dict[str, Any]) -> None:
        self.questions = sop["lead_qualification_questions"]

    def next_question(self, state: ConversationState) -> str | None:
        """Return the next unanswered qualification question, if any."""
        for question in self.questions:
            if question not in state.lead_answers:
                return question
        return None

    def record_answer(self, state: ConversationState, question: str, answer: str) -> None:
        state.lead_answers[question] = answer
        if question not in state.lead_questions_asked:
            state.lead_questions_asked.append(question)

    def try_capture_from_message(self, state: ConversationState, user_message: str) -> None:
        """If we're awaiting an answer, associate the user's reply with the pending question."""
        pending = self.next_question(state)
        if pending and pending in state.lead_questions_asked:
            self.record_answer(state, pending, user_message.strip())

    def inject_qualification_prompt(self, state: ConversationState, reply: str) -> str:
        """Append the next lead question to the reply when appropriate."""
        if state.is_escalated:
            return reply

        answered = len(state.lead_answers)
        if answered >= len(self.questions):
            state.stage = ConversationStage.FAQ
            return reply

        next_q = self.next_question(state)
        if next_q is None:
            return reply

        # Ask first question after initial FAQ exchange; subsequent after each answer
        user_turns = sum(1 for m in state.messages if m.role == "user")
        if user_turns >= 1 and (answered == 0 or next_q not in state.lead_questions_asked):
            if next_q not in state.lead_questions_asked:
                state.lead_questions_asked.append(next_q)
                state.stage = ConversationStage.LEAD_QUALIFICATION
                return f"{reply}\n\n{next_q}"

        return reply

    def is_complete(self, state: ConversationState) -> bool:
        return len(state.lead_answers) >= len(self.questions)

    def summary_text(self, state: ConversationState) -> str:
        if not state.lead_answers:
            return "No lead qualification data collected."
        lines = []
        for q, a in state.lead_answers.items():
            lines.append(f"  Q: {q}")
            lines.append(f"  A: {a}")
        return "\n".join(lines)
