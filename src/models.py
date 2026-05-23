"""Data models for conversation state and AI responses."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class EscalationReason(str, Enum):
    LOW_CONFIDENCE = "low_confidence"
    OUT_OF_SCOPE = "out_of_scope"
    COMPLAINT = "complaint"
    MEDICAL_QUESTION = "medical_question"
    PRICING_NEGOTIATION = "pricing_negotiation"
    ANGRY_SENTIMENT = "angry_sentiment"
    EXPLICIT_ESCALATION = "explicit_escalation"
    UNANSWERED_THRESHOLD = "unanswered_threshold"


class ConversationStage(str, Enum):
    GREETING = "greeting"
    FAQ = "faq"
    LEAD_QUALIFICATION = "lead_qualification"
    ESCALATED = "escalated"
    SUMMARY = "summary"


@dataclass
class Message:
    role: str  # "user" | "assistant" | "system"
    content: str
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


@dataclass
class EscalationEvent:
    reason: EscalationReason
    detail: str
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


@dataclass
class AIResponse:
    reply: str
    confidence: float
    should_escalate: bool
    escalation_reason: str | None
    sop_gap: bool
    detected_intent: str


@dataclass
class ConversationState:
    session_id: str
    messages: list[Message] = field(default_factory=list)
    stage: ConversationStage = ConversationStage.GREETING
    lead_answers: dict[str, str] = field(default_factory=dict)
    lead_questions_asked: list[str] = field(default_factory=list)
    sop_gaps: list[str] = field(default_factory=list)
    unanswered_sop_count: int = 0
    escalations: list[EscalationEvent] = field(default_factory=list)
    is_escalated: bool = False
    customer_intent: str = ""

    def add_message(self, role: str, content: str) -> None:
        self.messages.append(Message(role=role, content=content))

    def conversation_history(self) -> list[dict[str, str]]:
        return [{"role": m.role, "content": m.content} for m in self.messages]


@dataclass
class SessionSummary:
    customer_intent: str
    key_details: dict[str, Any]
    sop_gaps: list[str]
    escalations: list[dict[str, str]]
    recommended_next_action: str
    lead_qualification_summary: str
