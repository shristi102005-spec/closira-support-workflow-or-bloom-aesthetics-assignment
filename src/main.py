#!/usr/bin/env python3
"""CLI entry point for the Bloom Aesthetics support workflow."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Allow running as `python -m src.main` or `python src/main.py`
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.workflow import SupportWorkflow
from src.voice_agent import VoiceAgent


def setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def main() -> int:
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="Bloom Aesthetics AI customer support workflow (Closira demo)"
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Run without API calls (deterministic demo responses)",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable debug logging"
    )
    parser.add_argument(
        "--sop",
        type=str,
        default=None,
        help="Path to custom SOP JSON file",
    )
    parser.add_argument(
        "--voice",
        action="store_true",
        help="Speak assistant replies aloud (requires edge-tts)",
    )
    args = parser.parse_args()

    mock_mode = args.mock or os.environ.get("MOCK_MODE", "").lower() == "true"

    if not mock_mode and not os.environ.get("OPENAI_API_KEY"):
        print(
            "Error: OPENAI_API_KEY not set. Copy .env.example to .env and add your key,\n"
            "or run with --mock for offline demo mode.\n",
            file=sys.stderr,
        )
        return 1

    setup_logging(args.verbose)
    workflow = SupportWorkflow(mock_mode=mock_mode, sop_path=args.sop)
    voice = VoiceAgent(enabled=args.voice)
    state = workflow.start_session()

    print("\n" + "=" * 60)
    print("  Bloom Aesthetics Clinic — Closira Support Assistant")
    if args.voice:
        print("  [Voice mode ON — assistant replies will be spoken]")
    print("=" * 60)
    print(f"\nAssistant: {workflow.GREETING}\n")
    if args.voice:
        voice.speak(workflow.GREETING)
    print("Commands: 'quit' or 'exit' to end session and view summary\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n")
            break

        if not user_input:
            continue

        if user_input.lower() in ("quit", "exit", "bye", "end"):
            break

        reply = workflow.handle_message(state, user_input)
        print(f"\nAssistant: {reply}\n")
        if args.voice:
            voice.speak(reply)

        if state.is_escalated:
            print("[Session escalated to human agent — you may type 'quit' to end.]\n")

    print(workflow.end_session(state))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
