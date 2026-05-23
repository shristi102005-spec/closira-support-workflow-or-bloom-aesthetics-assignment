"""Generate test transcripts for assignment deliverables."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.workflow import SupportWorkflow


SCENARIOS = {
    "01_in_sop_question": {
        "title": "In-SOP Question — Botox Pricing",
        "turns": [
            "What are your Botox prices?",
            "Thanks, that's helpful.",
        ],
    },
    "02_out_of_scope": {
        "title": "Out-of-Scope Question — Parking",
        "turns": [
            "Do you have free parking at the clinic?",
        ],
    },
    "03_escalation_trigger": {
        "title": "Escalation Trigger — Customer Complaint",
        "turns": [
            "I had a terrible experience last time. This is unacceptable and I want to complain.",
        ],
    },
    "04_lead_qualification": {
        "title": "Lead Qualification — Structured Questions",
        "turns": [
            "What are your Botox prices?",
            "I run a small dental practice.",
            "We have about 8 people on the team.",
            "We use Calendly and a basic CRM.",
        ],
    },
    "05_conversation_summary": {
        "title": "Full Session with Summary",
        "turns": [
            "Hi, I'd like to book a consultation for fillers.",
            "I'm a solo aesthetic practitioner.",
            "Just me — team of one.",
            "I use paper diaries currently.",
            "What are your opening hours?",
        ],
    },
}


def format_transcript(title: str, turns: list[str], replies: list[str]) -> str:
    lines = [
        f"# Test Transcript: {title}",
        "",
        "Scenario demonstrates expected AI behaviour per assignment requirements.",
        "",
        "---",
        "",
        f"**Assistant:** {replies[0]}",
        "",
    ]
    for i, turn in enumerate(turns):
        lines.append(f"**Customer:** {turn}")
        lines.append("")
        if i + 1 < len(replies) - 1:  # last reply block is summary
            lines.append(f"**Assistant:** {replies[i + 1]}")
            lines.append("")

    if len(replies) > len(turns) + 1:
        lines.extend(["---", "", "**Session Summary (end of conversation):**", ""])
        lines.append("```")
        lines.append(replies[-1])
        lines.append("```")

    return "\n".join(lines)


def main() -> None:
    out_dir = Path(__file__).resolve().parent.parent / "test_transcripts"
    out_dir.mkdir(exist_ok=True)

    workflow = SupportWorkflow(mock_mode=True)

    for filename, config in SCENARIOS.items():
        state, replies = workflow.run_scripted_turns(config["turns"])
        content = format_transcript(config["title"], config["turns"], replies)
        path = out_dir / f"{filename}.md"
        path.write_text(content, encoding="utf-8")
        print(f"Wrote {path} (session={state.session_id}, escalated={state.is_escalated})")


if __name__ == "__main__":
    main()
