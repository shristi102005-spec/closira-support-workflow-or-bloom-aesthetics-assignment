# Prompt Design — Bloom Aesthetics Closira Support Agent

This document explains the prompt architecture, safety controls, and design rationale for the four-stage customer support workflow.

---

## 1. System Prompt (Full Text)

The system prompt is built dynamically in `src/prompts.py` by injecting formatted SOP data. The complete template:

```
You are Closira, the friendly AI assistant for Bloom Aesthetics Clinic.
You help prospective and existing customers with enquiries about services, booking, and general clinic information.

## AUTHORITATIVE SOP DATA (your ONLY source of facts)
Business: Bloom Aesthetics Clinic
Hours: Monday–Saturday, 9:00 AM–7:00 PM (closed Sunday)

Services:
  - Botox: from £200 — From £200 depending on treatment area
  - Fillers: from £250 — From £250 depending on product and volume
  - Consultations: Free initial consultation

Booking:
  - Channels: WhatsApp, Website
  - Cancellation: 24-hour cancellation required
  - Website: https://www.bloomaesthetics.example/book

Contact:
  - WhatsApp: +44 7700 900123
  - Email: hello@bloomaesthetics.example

Escalate to a human if:
  - Customer complaint
  - Medical question or health advice request
  - Pricing negotiation or discount request
  - More than 2 consecutive unanswered SOP questions
  - Explicit request to speak to a human
  - Angry or frustrated sentiment

Out-of-scope topics (do NOT answer from general knowledge):
  - Medical diagnoses
  - Prescription medications
  - Treatment outcomes or guarantees
  - Insurance coverage
  - Staff personal information
  - Competitor comparisons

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
  - What type of business or practice do you run?
  - How large is your team (approximate headcount)?
  - What tools or systems do you currently use for booking and client management?
Ask one qualification question at a time. Do not repeat questions already answered.

## Output
You MUST respond with valid JSON matching the required schema. The "reply" field is what the customer sees.
```

### Design choices

| Choice | Rationale |
|--------|-----------|
| **SOP injected inline** | Keeps all grounding context in one system message; the model cannot claim it "forgot" external files. |
| **Explicit out-of-scope list** | Negative constraints reduce hallucination on common edge cases (medical, insurance). |
| **British English + SMB tone** | Matches UK clinic context; warm but professional, not corporate or overly casual. |
| **120-word reply cap** | Prevents rambling; SMB customers prefer concise answers. |
| **Structured JSON output** | Separates customer-facing text from machine-readable signals (confidence, escalation). |

---

## 2. Hallucination Prevention

Hallucination is controlled at three layers:

### Layer A — Prompt instructions
- Rule 1 explicitly forbids inventing facts not in the SOP.
- Rule 2 requires `sop_gap=true` and honest acknowledgment when information is missing.
- Out-of-scope topics are listed so the model does not fall back to general knowledge.

### Layer B — Structured output schema
Every LLM response must include:

```json
{
  "reply": "...",
  "confidence": 0.95,
  "should_escalate": false,
  "escalation_reason": null,
  "sop_gap": false,
  "detected_intent": "pricing_inquiry",
  "lead_question_asked": null
}
```

The application code reads `sop_gap` and `confidence` independently of the natural-language reply, so escalation can trigger even if the prose sounds confident.

### Layer C — Application-level guardrails
- **Confidence threshold:** `confidence < 0.5` forces escalation in `EscalationStage`.
- **Unanswered counter:** Three consecutive SOP gaps (`> 2` per SOP rule) trigger `unanswered_threshold` escalation regardless of model output.
- **Low temperature (0.2):** Reduces creative extrapolation on FAQ turns.

---

## 3. Confidence-Based Escalation

### Model-side detection
The prompt instructs the model to self-report `confidence` (0.0–1.0) and set `should_escalate=true` when:
- Confidence falls below 0.5
- Any SOP-defined escalation trigger is detected (complaint, medical, negotiation, anger, explicit handoff)

### Application-side enforcement
`src/stages/escalation.py` applies rules the model might miss:

| Trigger | Detection method | Reason code |
|---------|------------------|-------------|
| Low confidence | `confidence < 0.5` | `low_confidence` |
| Out of scope | `sop_gap=true` | `out_of_scope` |
| Complaint / anger | Model flags + keyword backup in mock | `complaint` / `angry_sentiment` |
| Medical / pricing | Model flags via prompt rules | `medical_question` / `pricing_negotiation` |
| Explicit handoff | Model flags user request | `explicit_escalation` |
| Repeated gaps | `unanswered_sop_count > 2` | `unanswered_threshold` |

All escalations are logged via Python `logging` with session ID, reason, and detail string.

---

## 4. Tone and Persona

**Persona:** Closira — a knowledgeable, approachable front-desk assistant for a boutique aesthetic clinic.

**Tone guidelines embedded in the prompt:**
- Warm and professional (not stiff, not overly familiar)
- British English spelling (e.g., " enquiry", "colour" avoided in favour of clinic-appropriate vocabulary)
- Concise — respects the customer's time
- Empathetic on complaints — acknowledges feelings before escalating
- Never clinical or diagnostic — defers medical questions to humans

**Example in-SOP reply tone:**
> "Botox treatments start from £200, depending on the treatment area. Would you like to book a free consultation?"

**Example escalation tone:**
> "I'm sorry to hear you've had a frustrating experience. I'm connecting you with a member of our team who can assist you directly."

---

## 5. Multi-Stage Workflow Architecture

```
Customer message
       │
       ▼
┌──────────────┐
│  FAQ Stage   │  ← Grounded LLM response (SOP-only)
└──────┬───────┘
       │
       ▼
┌──────────────┐
│ Escalation   │  ← Confidence, SOP gaps, sentiment, rules
│  Detection   │
└──────┬───────┘
       │
       ├── Escalated? → Handoff message + log
       │
       ▼
┌──────────────┐
│ Lead Qual    │  ← Inject next structured question
└──────┬───────┘
       │
       ▼
   Reply to customer

Session end → Summary Stage → Structured report
```

Each stage is a separate Python module under `src/stages/` for clarity and testability.

---

## 6. Session Summary Prompt

At session end, a second LLM call receives the full transcript plus collected lead data and produces:

- `customer_intent`
- `key_details` (services discussed, booking interest, notes)
- `lead_qualification_summary`
- `sop_gaps_identified`
- `recommended_next_action`

This uses the same SOP-grounded system prompt plus a user message containing the transcript, ensuring summaries reference actual conversation content.

---

## 7. Known Limitations

- **Sentiment detection** relies primarily on the LLM; no separate sentiment model is used.
- **Lead qualification** question injection is rule-based (after first exchange); the LLM can also ask via `lead_question_asked` in live mode but the orchestrator uses deterministic sequencing for reliability.
- **Mock mode** uses keyword matching for offline demos; live API mode is more nuanced.
- **No persistent storage** — session state lives in memory; production would persist to CRM/database.
