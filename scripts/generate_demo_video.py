#!/usr/bin/env python3
"""Generate demo walkthrough video — silent or with voice narration."""

from __future__ import annotations

import argparse
import asyncio
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SCRIPTS))

from video_render import (  # noqa: E402
    chunk_lines,
    render_frame,
    run_scenario,
    title_frame,
)
from src.voice_agent import VoiceAgent  # noqa: E402

OUT_PATH = ROOT / "tests" / "demo_walkthrough.mp4"
AUDIO_CACHE = ROOT / "tests" / ".audio_cache"
FPS = 2


@dataclass
class NarratedSegment:
    title: str
    narration: str
    body_lines: list[str] = field(default_factory=list)
    is_title: bool = False
    subtitle: str = ""
    audio_path: Path | None = None


def build_segments() -> list[NarratedSegment]:
    segments: list[NarratedSegment] = []

    segments.append(
        NarratedSegment(
            title="Bloom Aesthetics — Closira Demo",
            narration=(
                "Welcome to the Bloom Aesthetics AI customer support workflow. "
                "This demo covers four stages: FAQ answering from SOP data, "
                "lead qualification, escalation detection, and conversation summary."
            ),
            is_title=True,
            subtitle="Bloom Aesthetics Clinic\nFAQ · Lead Qual · Escalation · Summary",
        )
    )

    scenarios = [
        (
            "1. In-SOP — Botox Pricing",
            (
                "Scenario one: the customer asks about Botox prices. "
                "The assistant answers from the SOP only — Botox starts from two hundred pounds — "
                "without inventing details."
            ),
            ["What are your Botox prices?", "Thanks, that's helpful."],
        ),
        (
            "2. Out-of-Scope — Parking",
            (
                "Scenario two: the customer asks about free parking, which is not in the SOP. "
                "The system acknowledges the gap and escalates to a human instead of guessing."
            ),
            ["Do you have free parking at the clinic?"],
        ),
        (
            "3. Escalation — Complaint",
            (
                "Scenario three: the customer raises a complaint. "
                "The assistant responds with empathy and escalates with a logged reason."
            ),
            [
                "I had a terrible experience last time. "
                "This is unacceptable and I want to complain."
            ],
        ),
        (
            "4. Lead Qualification",
            (
                "Scenario four: lead qualification. "
                "After answering a pricing question, the assistant asks about business type, "
                "team size, and current tools — one question at a time."
            ),
            [
                "What are your Botox prices?",
                "I run a small dental practice.",
                "We have about 8 people on the team.",
                "We use Calendly and a basic CRM.",
            ],
        ),
        (
            "5. Session Summary",
            (
                "Scenario five: a full booking enquiry ending with a structured session summary "
                "covering intent, collected details, and recommended next action."
            ),
            [
                "Hi, I'd like to book a consultation for fillers.",
                "I'm a solo aesthetic practitioner.",
                "Just me — team of one.",
                "I use paper diaries currently.",
                "What are your opening hours?",
            ],
        ),
    ]

    for name, narration, turns in scenarios:
        segments.append(
            NarratedSegment(
                title=name,
                narration=narration,
                is_title=True,
                subtitle=name.split(". ", 1)[-1],
            )
        )
        segments.append(
            NarratedSegment(title=name, narration="", body_lines=run_scenario(name, turns))
        )

    segments.append(
        NarratedSegment(
            title="Thank You",
            narration=(
                "This prototype includes prompt design documentation, test transcripts, "
                "and automated tests. Thank you for watching."
            ),
            is_title=True,
            subtitle="prompt_design.md · test_transcripts/ · pytest",
        )
    )
    return segments


def build_silent_video(out_path: Path) -> None:
    import imageio.v2 as imageio
    import numpy as np

    frames: list = []
    for seg in build_segments():
        if seg.is_title:
            for _ in range(FPS * 3):
                frames.append(title_frame(seg.title, seg.subtitle))
        elif seg.body_lines:
            for chunk in chunk_lines(seg.body_lines):
                for _ in range(FPS * 3):
                    frames.append(render_frame(seg.title, chunk))

    with imageio.get_writer(str(out_path), fps=FPS, codec="libx264", quality=8) as writer:
        for frame in frames:
            writer.append_data(np.array(frame))


async def synthesize_narration(segments: list[NarratedSegment], voice: VoiceAgent) -> None:
    AUDIO_CACHE.mkdir(parents=True, exist_ok=True)
    for idx, seg in enumerate(segments):
        if not seg.narration.strip():
            continue
        path = AUDIO_CACHE / f"seg_{idx:02d}.mp3"
        if not path.exists():
            print(f"  Synthesizing: {seg.title[:50]}...")
            await voice.save_speech(seg.narration, path)
        seg.audio_path = path


def build_narrated_video(out_path: Path) -> None:
    import numpy as np
    from moviepy import AudioFileClip, ImageClip, concatenate_videoclips

    segments = build_segments()
    voice = VoiceAgent(enabled=True)

    print("Generating narration (Edge TTS)...")
    asyncio.run(synthesize_narration(segments, voice))

    clips = []
    for seg in segments:
        if seg.is_title:
            frame = title_frame(seg.title, seg.subtitle)
            duration = 4.0
            if seg.audio_path and seg.audio_path.exists():
                audio = AudioFileClip(str(seg.audio_path))
                duration = max(float(audio.duration) + 0.5, 3.0)
                clip = ImageClip(np.array(frame)).with_duration(duration).with_audio(audio)
            else:
                clip = ImageClip(np.array(frame)).with_duration(duration)
            clips.append(clip)
        elif seg.body_lines:
            chunks = chunk_lines(seg.body_lines, chunk_size=16)
            if seg.audio_path and seg.audio_path.exists():
                audio = AudioFileClip(str(seg.audio_path))
                duration = float(audio.duration) + 0.5
                per_chunk = duration / max(len(chunks), 1)
                visual = [
                    ImageClip(np.array(render_frame(seg.title, c))).with_duration(per_chunk)
                    for c in chunks
                ]
                from moviepy import concatenate_videoclips as concat

                video = concat(visual, method="compose").with_audio(audio)
                clips.append(video)
            else:
                for chunk in chunks:
                    clips.append(
                        ImageClip(np.array(render_frame(seg.title, chunk))).with_duration(3.0)
                    )

    final = concatenate_videoclips(clips, method="compose")
    out_path.parent.mkdir(exist_ok=True)
    final.write_videofile(str(out_path), fps=24, codec="libx264", audio_codec="aac", logger=None)
    print(f"Duration: {final.duration:.0f}s")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate demo walkthrough MP4")
    parser.add_argument(
        "--voice",
        action="store_true",
        default=True,
        help="Include voice narration (default: on)",
    )
    parser.add_argument(
        "--silent",
        action="store_true",
        help="Generate silent video without narration",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=str(OUT_PATH),
        help="Output video path",
    )
    args = parser.parse_args()
    out_path = Path(args.output)

    if args.silent:
        print("Building silent video...")
        build_silent_video(out_path)
    else:
        print("Building narrated video with voice agent...")
        try:
            build_narrated_video(out_path)
        except ImportError:
            print("Installing moviepy and edge-tts...")
            import subprocess

            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", "moviepy", "edge-tts", "-q"]
            )
            build_narrated_video(out_path)

    size_kb = out_path.stat().st_size // 1024
    print(f"Done: {out_path} ({size_kb} KB)")


if __name__ == "__main__":
    main()
