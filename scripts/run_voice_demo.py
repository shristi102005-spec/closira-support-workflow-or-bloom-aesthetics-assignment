"""Run all assignment scenarios with spoken narration (voice agent demo)."""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.voice_agent import VoiceAgent  # noqa: E402
from src.workflow import SupportWorkflow  # noqa: E402

SCENARIO_NARRATIONS = [
    (
        "Scenario one: In SOP question.",
        "The customer asks about Botox prices.",
        ["What are your Botox prices?"],
    ),
    (
        "Scenario two: Out of scope question.",
        "The customer asks about parking, which is not in the SOP. The system escalates instead of guessing.",
        ["Do you have free parking at the clinic?"],
    ),
    (
        "Scenario three: Escalation trigger.",
        "The customer expresses a complaint. The assistant responds empathetically and hands off to a human.",
        ["I had a terrible experience last time. This is unacceptable and I want to complain."],
    ),
    (
        "Scenario four: Lead qualification.",
        "The assistant asks structured questions about business type, team size, and tools.",
        [
            "What are your Botox prices?",
            "I run a small dental practice.",
            "We have about 8 people on the team.",
            "We use Calendly and a basic CRM.",
        ],
    ),
    (
        "Scenario five: Full session with summary.",
        "A complete booking enquiry ending with a structured session summary.",
        [
            "Hi, I'd like to book a consultation for fillers.",
            "I'm a solo aesthetic practitioner.",
            "Just me, team of one.",
            "I use paper diaries currently.",
            "What are your opening hours?",
        ],
    ),
]


def run_voice_demo() -> None:
    voice = VoiceAgent(enabled=True)
    workflow = SupportWorkflow(mock_mode=True)

    intro = (
        "Welcome to Bloom Aesthetics Clinic. "
        "This voice agent demo walks through all five assignment scenarios."
    )
    print(f"\n[Narrator] {intro}\n")
    voice.speak(intro)
    time.sleep(0.5)

    for title, setup, turns in SCENARIO_NARRATIONS:
        print(f"\n{'=' * 60}\n{title}\n{setup}\n{'=' * 60}\n")
        voice.speak(f"{title} {setup}")

        state = workflow.start_session()
        print(f"Assistant: {workflow.GREETING}\n")
        voice.speak(workflow.GREETING)

        for turn in turns:
            print(f"You: {turn}")
            voice.speak(f"Customer says: {turn}")
            reply = workflow.handle_message(state, turn)
            print(f"Assistant: {reply}\n")
            voice.speak(reply)
            if state.is_escalated:
                print("[Escalated to human agent]\n")
                voice.speak("Session escalated to a human agent.")

        summary = workflow.end_session(state)
        print(summary)
        voice.speak(
            "Session complete. Here is the structured summary with customer intent, "
            "lead qualification details, and recommended next action."
        )

    outro = "Voice agent demo complete. Thank you for watching."
    print(f"\n[Narrator] {outro}\n")
    voice.speak(outro)


if __name__ == "__main__":
    run_voice_demo()
