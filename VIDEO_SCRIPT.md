# Video Walkthrough Script — Bloom Aesthetics Closira Demo

**Target length:** 3–4 minutes (assignment allows 2–5 min)  
**Demo command:** `python -m src.main --mock` (deterministic, no API key)  
**Generated video:** `tests/demo_walkthrough.mp4` (auto-generated terminal walkthrough)

---

## Scene 1 — Hook & Architecture (0:00 – 0:35)

**On screen:** Project folder in VS Code, or architecture overview.

**Script:**
> This is my Closira assignment — an AI customer support workflow for Bloom Aesthetics Clinic. It's a Python CLI that demonstrates four stages: FAQ answering from SOP data, lead qualification, escalation detection, and end-of-session summary.

**Show briefly:**
- `data/sop.json` — the only source of truth
- `src/stages/` — faq, lead_qualification, escalation, summary
- `src/workflow.py` — orchestrator

**Optional:**
> Safety is built in at three layers: prompt instructions, structured JSON output, and application-level escalation rules.

---

## Scene 2 — Setup & Launch (0:35 – 0:55)

**On screen:** Terminal.

```powershell
cd Assignment
.venv\Scripts\activate
python -m src.main --mock
```

**Script:**
> I'm running in mock mode for a reliable demo — same workflow logic, no API key needed. With a live API key in `.env`, run without `--mock`.

---

## Scene 3 — Scenario 1: In-SOP Question (0:55 – 1:20)

**Type:**
```
What are your Botox prices?
```

**Expected:** Botox from £200; may offer free consultation.

**Script:**
> The customer asks about Botox pricing. The AI answers only from the SOP — £200 starting price — and doesn't invent package deals or discounts.

**Flash:** `data/sop.json` Botox entry.

---

## Scene 4 — Scenario 2: Out-of-Scope → Escalation (1:20 – 1:50)

**Type:**
```
Do you have free parking at the clinic?
```

**Expected:** Acknowledges gap, escalates, shows WhatsApp/email handoff.

**Script:**
> Parking isn't in the SOP. Instead of guessing, the system flags a SOP gap, escalates as out-of-scope, and hands off to a human.

---

## Scene 5 — Scenario 3: Complaint Escalation (1:50 – 2:15)

**Restart CLI**, then type:
```
I had a terrible experience last time. This is unacceptable and I want to complain.
```

**Script:**
> For complaints, the tone is empathetic — acknowledge first, then escalate. The reason is logged as a complaint.

---

## Scene 6 — Scenario 4: Lead Qualification (2:15 – 2:55)

**Restart CLI.** Type in order:

```
What are your Botox prices?
I run a small dental practice.
We have about 8 people on the team.
We use Calendly and a basic CRM.
```

**Script:**
> After the first FAQ exchange, the workflow asks lead qualification questions one at a time — business type, team size, current tools. Answers are stored in session state.

---

## Scene 7 — Scenario 5: Session Summary (2:55 – 3:35)

**Type `quit`** after lead qualification (or run full session):

```
Hi, I'd like to book a consultation for fillers.
I'm a solo aesthetic practitioner.
Just me — team of one.
I use paper diaries currently.
What are your opening hours?
quit
```

**Script:**
> On quit, the summary stage produces a structured handoff: intent, collected details, SOP gaps, escalations, and recommended next action.

---

## Scene 8 — Prompt Design & Tests (3:35 – 4:15)

**Show:** `prompt_design.md`

```powershell
pytest tests/ -v
```

**Script:**
> Prompt design is documented in prompt_design.md. Six automated tests cover the five required behaviours. Sample transcripts are in test_transcripts/.

---

## Scene 9 — Close (4:15 – 4:30)

**Script:**
> Trade-offs: CLI only, no persistent CRM, mock mode uses keywords while live API is more nuanced. Each stage is separated for independent testing. Thanks for watching.

---

## Copy-paste block (recording)

```
What are your Botox prices?
Do you have free parking at the clinic?
quit

[restart]
I had a terrible experience last time. This is unacceptable and I want to complain.
quit

[restart]
What are your Botox prices?
I run a small dental practice.
We have about 8 people on the team.
We use Calendly and a basic CRM.
quit
```

---

## Recording checklist

| Item | Done? |
|------|-------|
| Terminal font 14+ | ☐ |
| Use `--mock` | ☐ |
| All 5 scenarios shown | ☐ |
| SOP-only grounding mentioned | ☐ |
| Escalation with reason shown | ☐ |
| Lead qual + summary shown | ☐ |
| `prompt_design.md` mentioned | ☐ |
| Under 5 minutes | ☐ |

---

## Short version (~2 min)

1. Intro + architecture (20 s)
2. In-SOP Botox price (25 s)
3. Out-of-scope parking (25 s)
4. Lead qual (2 turns) + quit → summary (40 s)
5. prompt_design.md + pytest (20 s)

Complaint scenario covered in `test_transcripts/03_escalation_trigger.md` if cut for time.

---

## Regenerate auto video

```powershell
# With voice narration (default)
python scripts/generate_demo_video.py

# Silent version
python scripts/generate_demo_video.py --silent
```

Output: `tests/demo_walkthrough.mp4`

## Voice agent demos

```powershell
# Speak through all 5 scenarios in the terminal (no typing)
python scripts/run_voice_demo.py

# Interactive CLI with spoken assistant replies
python -m src.main --mock --voice
```
