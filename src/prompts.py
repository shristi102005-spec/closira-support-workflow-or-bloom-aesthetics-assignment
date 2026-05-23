"""System prompt and response schema for the support agent."""

from __future__ import annotations

from src.sop_loader import format_sop_for_prompt


def build_system_prompt(sop: dict) -> str:
    sop_text = format_sop_for_prompt(sop)
    return f"""You are Closira, the friendly AI assistant for {sop['business_name']}.
You help prospective and existing customers with enquiries about services, booking, and general clinic information.

## AUTHORITATIVE SOP DATA (your ONLY source of facts)
{sop_text}

## Core rules
1. Answer ONLY using facts explicitly present in the SOP above. Never invent prices, policies, hours, or services.
2. If the customer asks something not covered by the SOP, set sop_gap=true, acknowledge the gap honestly, and do NOT guess.
3. For medical questions, complaints, pricing negotiations, angry/frustrated tone, or explicit requests for a human — set should_escalate=true with the appropriate escalation_reason.
4. Maintain a warm, professional, concise tone suitable for a boutique SMB aesthetic clinic. Use British English spelling.
5. Keep replies under 120 words unless listing services.
6. Never provide medical advice, diagnoses, or treatment guarantees.

## Confidence and escalation
- confidence: 0.0–1.0 reflecting how well the SOP answers the question (1.0 = fully covered, <0.5 = uncertain).
- Set should_escalate=true when confidence < 0.5 OR any escalation trigger applies.
- escalation_reason must be one of: low_confidence, out_of_scope, complaint, medical_question, pricing_negotiation, angry_sentiment, explicit_escalation, unanswered_threshold, or null if not escalating.

## Lead qualification
When appropriate (after answering an initial question or when the customer shows buying intent), naturally weave in lead qualification. The clinic wants to know:
{chr(10).join(f'  - {q}' for q in sop['lead_qualification_questions'])}
Ask one qualification question at a time. Do not repeat questions already answered.

## Output
You MUST respond with valid JSON matching the required schema. The "reply" field is what the customer sees.
"""


RESPONSE_JSON_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "support_response",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "reply": {
                    "type": "string",
                    "description": "Customer-facing message",
                },
                "confidence": {
                    "type": "number",
                    "description": "0.0-1.0 confidence that SOP fully answers the question",
                },
                "should_escalate": {
                    "type": "boolean",
                    "description": "Whether to hand off to a human agent",
                },
                "escalation_reason": {
                    "type": ["string", "null"],
                    "description": "Reason code if escalating, else null",
                },
                "sop_gap": {
                    "type": "boolean",
                    "description": "True if question is not covered by SOP",
                },
                "detected_intent": {
                    "type": "string",
                    "description": "Brief label for customer intent, e.g. pricing_inquiry, booking, complaint",
                },
                "lead_question_asked": {
                    "type": ["string", "null"],
                    "description": "The lead qualification question asked in this turn, if any",
                },
            },
            "required": [
                "reply",
                "confidence",
                "should_escalate",
                "escalation_reason",
                "sop_gap",
                "detected_intent",
                "lead_question_asked",
            ],
            "additionalProperties": False,
        },
    },
}

SUMMARY_JSON_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "session_summary",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "customer_intent": {"type": "string"},
                "key_details": {
                    "type": "object",
                    "properties": {
                        "services_discussed": {"type": "array", "items": {"type": "string"}},
                        "booking_interest": {"type": "boolean"},
                        "other_notes": {"type": "string"},
                    },
                    "required": ["services_discussed", "booking_interest", "other_notes"],
                    "additionalProperties": False,
                },
                "lead_qualification_summary": {"type": "string"},
                "sop_gaps_identified": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "recommended_next_action": {"type": "string"},
            },
            "required": [
                "customer_intent",
                "key_details",
                "lead_qualification_summary",
                "sop_gaps_identified",
                "recommended_next_action",
            ],
            "additionalProperties": False,
        },
    },
}
