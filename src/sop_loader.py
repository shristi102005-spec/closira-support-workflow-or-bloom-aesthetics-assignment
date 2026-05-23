"""Load and format SOP data for prompt injection."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_sop(path: Path | None = None) -> dict[str, Any]:
    sop_path = path or Path(__file__).resolve().parent.parent / "data" / "sop.json"
    with sop_path.open(encoding="utf-8") as f:
        return json.load(f)


def format_sop_for_prompt(sop: dict[str, Any]) -> str:
    """Render SOP as plain text for the system prompt."""
    lines = [
        f"Business: {sop['business_name']}",
        f"Hours: {sop['hours']['days']}, {sop['hours']['open']}–{sop['hours']['close']} "
        f"(closed {sop['hours']['closed']})",
        "",
        "Services:",
    ]
    for svc in sop["services"]:
        if svc["starting_price_gbp"] == 0:
            lines.append(f"  - {svc['name']}: {svc['price_note']}")
        else:
            lines.append(
                f"  - {svc['name']}: from £{svc['starting_price_gbp']} — {svc['price_note']}"
            )

    lines.extend(
        [
            "",
            "Booking:",
            f"  - Channels: {', '.join(sop['booking']['channels'])}",
            f"  - Cancellation: {sop['booking']['cancellation_policy']}",
            f"  - Website: {sop['booking']['website_url']}",
            "",
            "Contact:",
            f"  - WhatsApp: {sop['contact']['whatsapp']}",
            f"  - Email: {sop['contact']['email']}",
            "",
            "Escalate to a human if:",
        ]
    )
    for rule in sop["escalation_rules"]:
        lines.append(f"  - {rule}")

    lines.extend(["", "Out-of-scope topics (do NOT answer from general knowledge):"])
    for topic in sop["out_of_scope_topics"]:
        lines.append(f"  - {topic}")

    return "\n".join(lines)
