"""Basic workflow tests (run with MOCK_MODE, no API key required)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.models import EscalationReason
from src.sop_loader import load_sop
from src.workflow import SupportWorkflow


@pytest.fixture
def workflow() -> SupportWorkflow:
    return SupportWorkflow(mock_mode=True)


def test_sop_loads() -> None:
    sop = load_sop()
    assert sop["business_name"] == "Bloom Aesthetics Clinic"
    assert len(sop["services"]) == 3


def test_in_sop_botox_pricing(workflow: SupportWorkflow) -> None:
    state, replies = workflow.run_scripted_turns(["What are your Botox prices?"], end_after=False)
    assert "£200" in replies[1]
    assert not state.is_escalated


def test_out_of_scope_escalates(workflow: SupportWorkflow) -> None:
    state, replies = workflow.run_scripted_turns(
        ["Do you have free parking at the clinic?"], end_after=False
    )
    assert state.is_escalated
    assert state.escalations[0].reason == EscalationReason.OUT_OF_SCOPE


def test_complaint_escalates(workflow: SupportWorkflow) -> None:
    state, _ = workflow.run_scripted_turns(
        ["I had a terrible experience. This is unacceptable."], end_after=False
    )
    assert state.is_escalated
    assert state.escalations[0].reason == EscalationReason.COMPLAINT


def test_lead_qualification_collects_answers(workflow: SupportWorkflow) -> None:
    state, _ = workflow.run_scripted_turns(
        [
            "What are your Botox prices?",
            "I run a small dental practice.",
            "We have about 8 people.",
            "We use Calendly.",
        ],
        end_after=False,
    )
    assert len(state.lead_answers) >= 2


def test_session_summary_generated(workflow: SupportWorkflow) -> None:
    state, replies = workflow.run_scripted_turns(["What are your Botox prices?"])
    summary = replies[-1]
    assert "SESSION SUMMARY" in summary
    assert state.session_id
