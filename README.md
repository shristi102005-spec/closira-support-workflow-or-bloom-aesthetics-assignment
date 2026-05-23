# Bloom Aesthetics — AI Customer Support Workflow

A Python CLI demonstrating a four-stage AI-powered customer support workflow for **Closira** (demo SMB: Bloom Aesthetics Clinic). Built for the Closira assignment to showcase prompt design, multi-step AI logic, hallucination prevention, and escalation handling.

## Features

| Stage | Module | Description |
|-------|--------|-------------|
| **FAQ Answering** | `src/stages/faq.py` | Answers from SOP data only via structured OpenAI responses |
| **Lead Qualification** | `src/stages/lead_qualification.py` | Asks 2–3 structured questions and stores answers |
| **Escalation Detection** | `src/stages/escalation.py` | Flags low confidence, out-of-scope, complaints, and SOP rule breaches |
| **Conversation Summary** | `src/stages/summary.py` | Generates structured end-of-session report |

## SOP Data

The AI operates exclusively on `data/sop.json`, which contains:

- Business hours, services, and pricing (Botox from £200, Fillers from £250, free consultations)
- Booking channels (WhatsApp, website) and cancellation policy
- Escalation rules and out-of-scope topics
- Lead qualification question templates

See `prompt_design.md` for the full system prompt and design rationale.

## Requirements

- Python 3.10+
- OpenAI API key (or use `--mock` for offline demo)

## Setup

```bash
# Clone the repository
cd Assignment

# Create virtual environment (recommended)
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Configure API key
copy .env.example .env          # Windows
# cp .env.example .env          # macOS/Linux
# Edit .env and set OPENAI_API_KEY=sk-...
```

## Usage

### Interactive CLI

```bash
python -m src.main
```

Type your messages at the `You:` prompt. End the session with `quit`, `exit`, or `bye` to receive a structured summary.

### Mock mode (no API key)

```bash
python -m src.main --mock
```

Uses deterministic responses for demos, tests, and transcript generation.

### Generate test transcripts

```bash
python scripts/generate_transcripts.py
```

Writes five scenario transcripts to `test_transcripts/`.

### Run tests

```bash
pip install pytest
pytest tests/ -v
```

## Project Structure

```
Assignment/
├── data/
│   └── sop.json                 # Authoritative SOP source
├── src/
│   ├── main.py                  # CLI entry point
│   ├── workflow.py              # Orchestrator
│   ├── prompts.py               # System prompt + JSON schemas
│   ├── sop_loader.py            # SOP load/format
│   ├── models.py                # Data models
│   └── stages/
│       ├── faq.py               # Stage 1
│       ├── lead_qualification.py # Stage 2
│       ├── escalation.py        # Stage 3
│       └── summary.py           # Stage 4
├── scripts/
│   └── generate_transcripts.py
├── test_transcripts/            # Sample conversations (deliverable)
├── tests/
│   └── test_workflow.py
├── prompt_design.md             # Prompt documentation (deliverable)
├── requirements.txt
└── README.md
```

## Test Scenarios

| File | Scenario |
|------|----------|
| `01_in_sop_question.md` | Botox pricing answered from SOP |
| `02_out_of_scope.md` | Parking question → escalation, no guessing |
| `03_escalation_trigger.md` | Complaint → sentiment escalation |
| `04_lead_qualification.md` | Structured Q&A collected |
| `05_conversation_summary.md` | Full session with end summary |

## Trade-offs and Limitations

1. **CLI only** — No web UI; sufficient for demonstrating workflow logic per assignment brief.
2. **Single LLM provider** — OpenAI with JSON schema mode; Anthropic Claude would use an equivalent structured output approach.
3. **In-memory state** — Sessions are not persisted; production would write to a CRM.
4. **Mock mode simplification** — Keyword-based for offline use; live API mode handles nuance better.
5. **Lead qual sequencing** — Orchestrator injects questions deterministically after the first FAQ exchange for reliability; the LLM can also suggest questions in live mode.

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | — | Required unless using `--mock` |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model for FAQ and summary |
| `MOCK_MODE` | `false` | Set `true` to skip API calls |

## License

Submitted as a Closira assignment prototype.
