"""Shared terminal-style frame rendering for demo videos."""

from __future__ import annotations

import textwrap
from pathlib import Path

import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.workflow import SupportWorkflow

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1280, 720
BG = (18, 18, 24)
FG = (220, 220, 220)
ACCENT = (100, 180, 255)
GREEN = (120, 220, 140)
YELLOW = (255, 210, 80)
RED = (255, 120, 120)
FONT_SIZE = 22
LINE_HEIGHT = 28
MARGIN = 40
MAX_LINES = 22


def get_font(size: int = FONT_SIZE) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/cour.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/System/Library/Fonts/Menlo.ttc",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def wrap_lines(text: str, width: int = 95) -> list[str]:
    lines: list[str] = []
    for raw in text.splitlines():
        if not raw.strip():
            lines.append("")
            continue
        wrapped = textwrap.wrap(raw, width=width, break_long_words=False, break_on_hyphens=False)
        lines.extend(wrapped if wrapped else [""])
    return lines


def render_frame(title: str, body_lines: list[str], footer: str = "") -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)
    title_font = get_font(30)
    body_font = get_font(FONT_SIZE)
    small_font = get_font(16)

    draw.text((MARGIN, 24), title, fill=ACCENT, font=title_font)

    y = 80
    for line in body_lines[:MAX_LINES]:
        color = FG
        if line.startswith("You:"):
            color = GREEN
        elif line.startswith("Assistant:"):
            color = YELLOW
        elif line.startswith(">>>") or "ESCALATION" in line:
            color = RED
        elif line.startswith("="):
            color = ACCENT
        draw.text((MARGIN, y), line, fill=color, font=body_font)
        y += LINE_HEIGHT

    if footer:
        draw.text((MARGIN, HEIGHT - 36), footer, fill=(140, 140, 150), font=small_font)

    return img


def title_frame(text: str, subtitle: str = "") -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)
    title_font = get_font(42)
    sub_font = get_font(24)

    bbox = draw.textbbox((0, 0), text, font=title_font)
    tw = bbox[2] - bbox[0]
    draw.text(((WIDTH - tw) // 2, HEIGHT // 2 - 60), text, fill=ACCENT, font=title_font)

    if subtitle:
        lines = wrap_lines(subtitle, width=70)
        y = HEIGHT // 2 + 20
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=sub_font)
            lw = bbox[2] - bbox[0]
            draw.text(((WIDTH - lw) // 2, y), line, fill=FG, font=sub_font)
            y += 34

    return img


def run_scenario(name: str, turns: list[str]) -> list[str]:
    workflow = SupportWorkflow(mock_mode=True)
    state = workflow.start_session()
    lines = [f">>> Scenario: {name}", "", f"Assistant: {workflow.GREETING}", ""]

    for turn in turns:
        lines.append(f"You: {turn}")
        reply = workflow.handle_message(state, turn)
        for rline in reply.splitlines():
            lines.append(f"Assistant: {rline}")
        if state.is_escalated:
            lines.append(">>> ESCALATION logged — handoff to human")
        lines.append("")

    summary = workflow.end_session(state)
    lines.append("--- Session Summary ---")
    lines.extend(summary.splitlines())
    lines.append("")
    return lines


def chunk_lines(lines: list[str], chunk_size: int = 18) -> list[list[str]]:
    chunks: list[list[str]] = []
    for i in range(0, len(lines), chunk_size):
        chunks.append(lines[i : i + chunk_size])
    return chunks or [[]]
